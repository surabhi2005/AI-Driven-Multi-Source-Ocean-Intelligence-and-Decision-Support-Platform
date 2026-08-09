import os
import duckdb
import pandas as pd
import numpy as np

from sklearn.preprocessing import StandardScaler
from sklearn.cluster import DBSCAN
from sklearn.decomposition import PCA


PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..")
)

PROCESSED = os.path.join(PROJECT_ROOT, "processed")

INPUT = os.path.join(
    PROCESSED,
    "ocean_features.parquet"
)

OUTPUT = os.path.join(
    PROCESSED,
    "anomaly_dbscan.parquet"
)

MEMORY_LIMIT = "2GB"
THREADS = 4

EPS = 1.2
MIN_SAMPLES = 20

TRAINING_SIZE = 200_000


FEATURES = [
    "ocean_temperature",
    "eastward_current",
    "sea_surface_height",
    "u_wind",
    "v_wind",
    "wind_speed",
    "total_precipitation",
    "sst",
    "sst_anomaly",
    "wave_height",
    "wave_period",
    "pressure",
    "argo_temperature",
    "salinity",
    "calculated_wind_speed",
    "current_speed",
    "temperature_difference_abs",
    "sst_anomaly_abs",
    "wave_energy_proxy",
    "salinity_deviation"
]


print("=" * 70)
print("OCEAN DIGITAL TWIN - DBSCAN ANOMALY DETECTION")
print("=" * 70)

print("\nInput:")
print(INPUT)

print("\nOutput:")
print(OUTPUT)


if not os.path.isdir(PROCESSED):
    raise FileNotFoundError(
        f"Processed directory not found:\n{PROCESSED}"
    )


if not os.path.isfile(INPUT):
    print("\nInput file not found.")
    print("Available files:")

    for name in os.listdir(PROCESSED):
        print(" ", name)

    raise FileNotFoundError(INPUT)


print("\n✓ Input dataset found")


con = duckdb.connect()

con.execute(
    f"SET memory_limit='{MEMORY_LIMIT}'"
)

con.execute(
    f"SET threads={THREADS}"
)

print("\nDuckDB:")
print("Memory:", MEMORY_LIMIT)
print("Threads:", THREADS)


# Read schema without using DESCRIBE["column"]
schema = con.execute(
    f"""
    SELECT *
    FROM read_parquet('{INPUT}')
    LIMIT 0
    """
).fetchdf()

available_columns = list(schema.columns)


row_count = con.execute(
    f"""
    SELECT COUNT(*)
    FROM read_parquet('{INPUT}')
    """
).fetchone()[0]


print("\nDataset:")
print("Rows:", f"{row_count:,}")
print("Columns:", len(available_columns))


missing = [
    feature
    for feature in FEATURES
    if feature not in available_columns
]

if missing:
    print("\nMissing features:")

    for feature in missing:
        print(" ", feature)

    print("\nAvailable columns:")

    for column in available_columns:
        print(" ", column)

    con.close()

    raise ValueError(
        "DBSCAN input features are missing."
    )


if "ocean_risk_score" in FEATURES:
    raise ValueError(
        "ocean_risk_score must not be used by DBSCAN."
    )

if "ocean_risk_level" in FEATURES:
    raise ValueError(
        "ocean_risk_level must not be used by DBSCAN."
    )


print("\n✓ Required features verified")
print("✓ Risk features are excluded")


columns_to_read = [
    "time",
    "latitude",
    "longitude",
    "data_quality_level"
] + FEATURES


sql_columns = ", ".join(
    f'"{column}"'
    for column in columns_to_read
)


print("\nLoading data...")

df = con.execute(
    f"""
    SELECT {sql_columns}
    FROM read_parquet('{INPUT}')
    """
).fetchdf()


print("Rows loaded:", f"{len(df):,}")


X = df[FEATURES].copy()


print("\nCleaning features...")


for column in FEATURES:
    X[column] = pd.to_numeric(
        X[column],
        errors="coerce"
    )


X = X.replace(
    [np.inf, -np.inf],
    np.nan
)


missing_values = X.isna().sum()

print("\nMissing values:")

for column in FEATURES:
    count = int(missing_values[column])

    if count:
        percentage = (
            count / len(X)
        ) * 100

        print(
            f"{column:<35} "
            f"{count:>10,} "
            f"({percentage:>6.2f}%)"
        )


print("\nMedian imputation...")


for column in FEATURES:

    median = X[column].median()

    if pd.isna(median):
        median = 0.0

    X[column] = X[column].fillna(median)


print("✓ Missing values handled")


# ------------------------------------------------------------
# Use a representative sample for DBSCAN
# ------------------------------------------------------------

sample_size = min(
    TRAINING_SIZE,
    len(X)
)

print(
    "\nDBSCAN training sample:",
    f"{sample_size:,}"
)

# Adaptive sampling + PCA to reduce memory usage during DBSCAN
current_sample_size = sample_size
min_sample_size = 5_000
attempt = 0
dbscan = None
sample_labels = None
pca = None
scaler = StandardScaler()

while current_sample_size >= min_sample_size:

    attempt += 1

    print(f"\nAttempt {attempt}: sampling {current_sample_size:,} rows for DBSCAN")

    sample = X.sample(
        n=current_sample_size,
        random_state=42
    )

    print("\nStandardizing sample...")
    sample_scaled = scaler.fit_transform(
        sample.astype("float32")
    )

    # Reduce dimensionality before DBSCAN to lower memory & compute
    n_components = min(10, sample_scaled.shape[1])
    pca = PCA(n_components=n_components, random_state=42)
    sample_pca = pca.fit_transform(sample_scaled)

    print("✓ Standardization + PCA complete")

    print("\nRunning DBSCAN...")
    print("EPS:", EPS)
    print("Min samples:", MIN_SAMPLES)

    # Use single-threaded DBSCAN to reduce memory pressure from parallel workers
    dbscan = DBSCAN(
        eps=EPS,
        min_samples=MIN_SAMPLES,
        n_jobs=1
    )

    try:
        sample_labels = dbscan.fit_predict(sample_pca)
        # success
        break

    except MemoryError:
        print(f"MemoryError: DBSCAN failed on sample size {current_sample_size:,}, reducing sample and retrying")
        # halve the sample and retry
        current_sample_size = current_sample_size // 2
        continue

if sample_labels is None:
    raise MemoryError("DBSCAN failed on all sample sizes; consider increasing swap/temp space or using a smaller TRAINING_SIZE")


cluster_labels = sorted(
    set(sample_labels)
    - {-1}
)


noise_count = int(
    np.sum(sample_labels == -1)
)


print("\nDBSCAN completed")

print(
    "Clusters:",
    len(cluster_labels)
)

print(
    "Sample noise:",
    f"{noise_count:,}"
)


# ------------------------------------------------------------
# Build cluster centres
# ------------------------------------------------------------

print("\nCalculating cluster centres...")


centres = {}

for cluster_id in cluster_labels:

    mask = (
        sample_labels == cluster_id
    )

    points = sample_pca[mask]

    centres[cluster_id] = points.mean(
        axis=0
    )


# ------------------------------------------------------------
# Assign every dataset row to nearest DBSCAN cluster
# ------------------------------------------------------------

print("\nClassifying complete dataset...")



all_scaled = scaler.transform(
    X.astype("float32")
)

if pca is not None:
    all_transformed = pca.transform(all_scaled)
else:
    all_transformed = all_scaled


if not centres:

    print(
        "\nWARNING: DBSCAN did not create any clusters."
    )

    df["dbscan_cluster"] = -1
    df["dbscan_anomaly"] = 1
    df["dbscan_distance"] = np.nan
    distance_threshold = np.nan

else:

    centre_ids = np.array(
        list(centres.keys())
    )

    centre_matrix = np.vstack(
        [
            centres[c]
            for c in centre_ids
        ]
    )

    best_cluster = np.empty(
        len(all_scaled),
        dtype=np.int32
    )

    best_distance = np.empty(
        len(all_scaled),
        dtype=np.float32
    )

    chunk_size = 100_000

    for start in range(
        0,
        len(all_scaled),
        chunk_size
    ):

        end = min(
            start + chunk_size,
            len(all_scaled)
        )

        chunk = all_transformed[
            start:end
        ]

        distances = np.linalg.norm(
            chunk[:, None, :] -
            centre_matrix[None, :, :],
            axis=2
        )

        nearest = np.argmin(
            distances,
            axis=1
        )

        best_cluster[start:end] = (
            centre_ids[nearest]
        )

        best_distance[start:end] = (
            distances[
                np.arange(len(chunk)),
                nearest
            ]
        )

        print(
            f"  Processed "
            f"{end:,} / {len(all_scaled):,}"
        )


    # A point is considered a DBSCAN anomaly
    # when it is far from its learned cluster centre.

    distance_threshold = np.percentile(
        best_distance,
        99
    )


    df["dbscan_cluster"] = (
        best_cluster
    )

    df["dbscan_distance"] = (
        best_distance
    )

    df["dbscan_anomaly"] = (
        best_distance >= distance_threshold
    ).astype("int8")


print(
    "\nDistance threshold:",
    round(float(distance_threshold), 4)
)


# ------------------------------------------------------------
# Severity
# ------------------------------------------------------------

def severity(distance, anomaly):

    if anomaly == 0:
        return "NORMAL"

    if distance >= distance_threshold * 1.5:
        return "EXTREME"

    if distance >= distance_threshold * 1.25:
        return "HIGH"

    return "MEDIUM"


df["dbscan_severity"] = [
    severity(distance, anomaly)
    for distance, anomaly in zip(
        df["dbscan_distance"],
        df["dbscan_anomaly"]
    )
]


# ------------------------------------------------------------
# Physical anomaly classification
# ------------------------------------------------------------

def anomaly_type(row):

    types = []

    if (
        pd.notna(row["sst_anomaly"])
        and abs(row["sst_anomaly"]) >= 2
    ):
        types.append(
            "TEMPERATURE_ANOMALY"
        )

    if (
        pd.notna(row["salinity"])
        and abs(row["salinity"] - 35) >= 0.8
    ):
        types.append(
            "SALINITY_ANOMALY"
        )

    if (
        pd.notna(row["wave_height"])
        and row["wave_height"] >= 2
    ):
        types.append(
            "HIGH_WAVE"
        )

    if (
        pd.notna(row["wind_speed"])
        and row["wind_speed"] >= 10
    ):
        types.append(
            "STRONG_WIND"
        )

    if (
        pd.notna(row["eastward_current"])
        and abs(row["eastward_current"]) >= 1
    ):
        types.append(
            "STRONG_CURRENT"
        )

    if (
        row["dbscan_anomaly"] == 1
        and not types
    ):
        types.append(
            "MULTIVARIATE_ANOMALY"
        )

    if not types:
        return "NORMAL"

    return "|".join(types)


print("\nClassifying anomaly types...")


df["dbscan_anomaly_type"] = df.apply(
    anomaly_type,
    axis=1
)


# ------------------------------------------------------------
# Data types
# ------------------------------------------------------------

df["latitude"] = df[
    "latitude"
].astype("float32")

df["longitude"] = df[
    "longitude"
].astype("float32")

df["dbscan_cluster"] = df[
    "dbscan_cluster"
].astype("int32")

df["dbscan_anomaly"] = df[
    "dbscan_anomaly"
].astype("int8")

df["dbscan_distance"] = df[
    "dbscan_distance"
].astype("float32")


# ------------------------------------------------------------
# Save
# ------------------------------------------------------------

print("\nSaving output...")


df.to_parquet(
    OUTPUT,
    compression="zstd",
    index=False
)


print("✓ DBSCAN output saved")


# ------------------------------------------------------------
# Validation
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("DBSCAN VALIDATION")
print("=" * 70)


output_rows = len(df)

anomalies = int(
    df["dbscan_anomaly"].sum()
)

normal = (
    output_rows - anomalies
)

percentage = (
    anomalies / output_rows
) * 100


print(
    "\nInput rows :",
    f"{row_count:,}"
)

print(
    "Output rows:",
    f"{output_rows:,}"
)


if row_count == output_rows:
    print("✓ Row count preserved")
else:
    print("✗ Row count changed")


print("\nResults:")

print(
    "Clusters:",
    len(cluster_labels)
)

print(
    "Normal:",
    f"{normal:,}"
)

print(
    "Anomalies:",
    f"{anomalies:,}"
)

print(
    "Anomaly percentage:",
    f"{percentage:.2f}%"
)


print("\nSeverity:")

for name, count in (
    df["dbscan_severity"]
    .value_counts()
    .items()
):

    print(
        f"  {name}: {count:,}"
    )


print("\nAnomaly types:")

types = (
    df[
        df["dbscan_anomaly"] == 1
    ]["dbscan_anomaly_type"]
    .value_counts()
)

for name, count in types.items():

    print(
        f"  {name}: {count:,}"
    )


print("\nOutput:")
print(OUTPUT)


con.close()


print("\n" + "=" * 70)
print("DBSCAN COMPLETE")
print("=" * 70)

print(
    "\nPipeline:"
)

print(
    "Fusion → Feature Engineering → "
    "Isolation Forest → DBSCAN → "
    "Anomaly Validation → Prediction → "
    "Risk Engine → Digital Twin"
)

print("\nDone.")