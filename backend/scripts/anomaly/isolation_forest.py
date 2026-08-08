import os
import duckdb
import pandas as pd
import numpy as np

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


# ============================================================
# CONFIGURATION
# ============================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# isolation_forest.py
#        anomaly/
#          ↑
# scripts/
#          ↑
# project root
PROJECT_ROOT = os.path.abspath(
    os.path.join(SCRIPT_DIR, "..", "..", "..")
)

PROCESSED_DIR = os.path.join(
    PROJECT_ROOT,
    "processed"
)

INPUT = os.path.join(
    PROCESSED_DIR,
    "ocean_features.parquet"
)

OUTPUT = os.path.join(
    PROCESSED_DIR,
    "anomaly_isolation_forest.parquet"
)


# ============================================================
# DUCKDB
# ============================================================

MEMORY_LIMIT = "2GB"
THREADS = 4


# ============================================================
# ISOLATION FOREST
# ============================================================

RANDOM_STATE = 42

CONTAMINATION = 0.01

N_ESTIMATORS = 200

MAX_SAMPLES = 10000

TRAIN_SAMPLE_SIZE = 200000

PREDICTION_CHUNK_SIZE = 100000


# ============================================================
# FEATURES
# ============================================================
#
# IMPORTANT:
#
# Do NOT include:
#
#   ocean_risk_score
#   ocean_risk_level
#
# Risk belongs to the later Risk Engine.
#
# Also avoid directly using categorical risk-related fields.
#
# The model focuses on physical ocean/environmental behavior.
# ============================================================

FEATURES = [

    # --------------------------------------------------------
    # Ocean state
    # --------------------------------------------------------

    "ocean_temperature",

    "eastward_current",

    "sea_surface_height",


    # --------------------------------------------------------
    # Wind
    # --------------------------------------------------------

    "u_wind",

    "v_wind",

    "wind_speed",

    "calculated_wind_speed",


    # --------------------------------------------------------
    # Precipitation
    # --------------------------------------------------------

    "total_precipitation",


    # --------------------------------------------------------
    # SST
    # --------------------------------------------------------

    "sst",

    "sst_anomaly",

    "sst_anomaly_abs",

    "sst_ocean_temperature_difference",

    "temperature_difference_abs",


    # --------------------------------------------------------
    # Waves
    # --------------------------------------------------------

    "wave_height",

    "wave_period",

    "wave_energy_proxy",


    # --------------------------------------------------------
    # Salinity
    # --------------------------------------------------------

    "salinity",

    "salinity_deviation",


    # --------------------------------------------------------
    # Current engineered feature
    # --------------------------------------------------------

    "current_speed"
]


# ============================================================
# ANOMALY TYPE THRESHOLDS
# ============================================================
#
# These are NOT the Isolation Forest decision boundaries.
#
# They are only used to explain WHY an anomalous observation
# may be unusual.
# ============================================================

SST_ANOMALY_THRESHOLD = 2.0

SALINITY_DEVIATION_THRESHOLD = 0.8

WAVE_HEIGHT_THRESHOLD = 2.0

WIND_SPEED_THRESHOLD = 10.0

CURRENT_SPEED_THRESHOLD = 1.0


# ============================================================
# HEADER
# ============================================================

print("=" * 70)
print("OCEAN DIGITAL TWIN - ISOLATION FOREST")
print("=" * 70)

print("\nProject root:")
print(PROJECT_ROOT)

print("\nProcessed directory:")
print(PROCESSED_DIR)

print("\nInput:")
print(INPUT)

print("\nOutput:")
print(OUTPUT)


# ============================================================
# CHECK INPUT
# ============================================================

if not os.path.isfile(INPUT):

    print("\nERROR: Input dataset not found.")

    print("\nExpected:")
    print(INPUT)

    print("\nProcessed directory contents:")

    if os.path.isdir(PROCESSED_DIR):

        for name in os.listdir(PROCESSED_DIR):

            print(" ", name)

    else:

        print("Processed directory does not exist.")

    raise FileNotFoundError(INPUT)


print("\n✓ Feature dataset found")


# ============================================================
# CREATE OUTPUT DIRECTORY
# ============================================================

os.makedirs(
    PROCESSED_DIR,
    exist_ok=True
)


# ============================================================
# DUCKDB CONNECTION
# ============================================================

con = duckdb.connect()

con.execute(
    f"SET memory_limit='{MEMORY_LIMIT}'"
)

con.execute(
    f"SET threads={THREADS}"
)

print("\nDuckDB configuration")

print(
    "Memory:",
    MEMORY_LIMIT
)

print(
    "Threads:",
    THREADS
)


# ============================================================
# DATASET INFORMATION
# ============================================================

print("\nChecking input dataset...")


input_rows = con.execute(
    f"""
    SELECT COUNT(*)
    FROM read_parquet('{INPUT}')
    """
).fetchone()[0]


metadata = con.execute(
    f"""
    DESCRIBE SELECT *
    FROM read_parquet('{INPUT}')
    """
).fetchall()

available_columns = [
    row[0]
    for row in metadata
]


print(
    "Rows:",
    f"{input_rows:,}"
)

print(
    "Columns:",
    len(available_columns)
)


# ============================================================
# REQUIRED COLUMN CHECK
# ============================================================

required_columns = [

    "time",
    "latitude",
    "longitude",

    "data_quality_level"

] + FEATURES


missing_columns = [

    column

    for column in required_columns

    if column not in available_columns

]


if missing_columns:

    print("\nERROR: Required columns missing.")

    for column in missing_columns:

        print(
            "  Missing:",
            column
        )

    con.close()

    raise ValueError(
        "Required columns are missing from "
        "ocean_features.parquet"
    )


print("\n✓ Required columns verified")


# ============================================================
# RISK SEPARATION CHECK
# ============================================================

print("\nChecking pipeline separation...")


for forbidden in [
    "ocean_risk_score",
    "ocean_risk_level"
]:

    if forbidden in FEATURES:

        con.close()

        raise ValueError(
            f"{forbidden} must not be used "
            "by Isolation Forest."
        )


print(
    "✓ ocean_risk_score not used"
)

print(
    "✓ ocean_risk_level not used"
)


# ============================================================
# SELECT DATA
# ============================================================

selected_columns = [

    "time",
    "latitude",
    "longitude",
    "data_quality_level"

] + FEATURES


select_sql = ", ".join(
    selected_columns
)


print("\nReading anomaly detection data...")

df = con.execute(
    f"""
    SELECT
        {select_sql}
    FROM read_parquet('{INPUT}')
    """
).fetchdf()


print(
    "Rows loaded:",
    f"{len(df):,}"
)

print(
    "Columns loaded:",
    len(df.columns)
)


# ============================================================
# KEEP ORIGINAL VALUES
# ============================================================
#
# These values are preserved before imputation.
#
# The ML model receives imputed values.
# Anomaly explanation uses the original observations.
# ============================================================

original_features = df[
    FEATURES
].copy()


# ============================================================
# NUMERIC CLEANING
# ============================================================

print("\nCleaning numerical features...")


for column in FEATURES:

    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )


# Replace infinity
df[FEATURES] = df[
    FEATURES
].replace(
    [np.inf, -np.inf],
    np.nan
)


# ============================================================
# MISSING VALUE REPORT
# ============================================================

print("\nMissing values:")


missing_summary = df[
    FEATURES
].isna().sum()


for column in FEATURES:

    missing = int(
        missing_summary[column]
    )

    if missing > 0:

        percentage = (
            missing
            /
            len(df)
        ) * 100

        print(
            f"  {column:<40}"
            f"{missing:>10,}"
            f" ({percentage:>6.2f}%)"
        )


# ============================================================
# TRAINING SAMPLE
# ============================================================
#
# 1.13 million rows do not need to be used to construct
# the Isolation Forest.
#
# We use a representative sample for training.
#
# Then the trained model is applied to ALL rows.
# ============================================================

print("\nPreparing training sample...")


if len(df) > TRAIN_SAMPLE_SIZE:

    train_df = df.sample(
        n=TRAIN_SAMPLE_SIZE,
        random_state=RANDOM_STATE
    ).copy()

else:

    train_df = df.copy()


print(
    "Training rows:",
    f"{len(train_df):,}"
)


# ============================================================
# MEDIAN IMPUTATION
# ============================================================
#
# IMPORTANT:
#
# Missing values are NOT replaced with zero.
#
# Median is calculated from the training data only.
# ============================================================

print("\nCalculating training medians...")


medians = {}


for column in FEATURES:

    median_value = train_df[
        column
    ].median()

    if pd.isna(median_value):

        print(
            f"WARNING: {column} "
            "contains no usable values."
        )

        median_value = 0.0

    medians[column] = float(
        median_value
    )


# ============================================================
# APPLY MEDIANS
# ============================================================

train_X = train_df[
    FEATURES
].copy()


for column in FEATURES:

    train_X[column] = train_X[
        column
    ].fillna(
        medians[column]
    )


# ============================================================
# SCALE FEATURES
# ============================================================

print("\nStandardizing features...")


scaler = StandardScaler()


X_train = scaler.fit_transform(
    train_X.astype("float32")
)


# ============================================================
# TRAIN ISOLATION FOREST
# ============================================================

print("\nTraining Isolation Forest...")

print(
    "Estimators:",
    N_ESTIMATORS
)

print(
    "Contamination:",
    CONTAMINATION
)

print(
    "Max samples:",
    MAX_SAMPLES
)


model = IsolationForest(

    n_estimators=N_ESTIMATORS,

    contamination=CONTAMINATION,

    max_samples=MAX_SAMPLES,

    random_state=RANDOM_STATE,

    n_jobs=THREADS

)


model.fit(
    X_train
)


print(
    "✓ Isolation Forest trained"
)


# ============================================================
# RELEASE TRAINING DATA
# ============================================================

del train_df

del train_X

del X_train


# ============================================================
# CHUNKED PREDICTION
# ============================================================
#
# The model is already trained.
#
# We now predict the complete dataset in chunks.
#
# This avoids unnecessary memory spikes.
# ============================================================

print("\nDetecting anomalies...")

print(
    "Prediction chunk:",
    f"{PREDICTION_CHUNK_SIZE:,}"
)


all_predictions = []

all_scores = []


total_rows = len(df)


for start in range(
    0,
    total_rows,
    PREDICTION_CHUNK_SIZE
):

    end = min(
        start + PREDICTION_CHUNK_SIZE,
        total_rows
    )


    chunk = df.iloc[
        start:end
    ][FEATURES].copy()


    for column in FEATURES:

        chunk[column] = chunk[
            column
        ].fillna(
            medians[column]
        )


    X_chunk = scaler.transform(
        chunk.astype("float32")
    )


    predictions = model.predict(
        X_chunk
    )


    scores = model.decision_function(
        X_chunk
    )


    all_predictions.append(
        predictions.astype("int8")
    )


    all_scores.append(
        scores.astype("float32")
    )


    print(
        f"  Processed "
        f"{end:,} / {total_rows:,}"
    )


# ============================================================
# COMBINE PREDICTIONS
# ============================================================

predictions = np.concatenate(
    all_predictions
)


scores = np.concatenate(
    all_scores
)


# ============================================================
# ADD MODEL OUTPUT
# ============================================================

df[
    "isolation_forest_prediction"
] = predictions


df[
    "isolation_forest_score"
] = scores


# sklearn:

# +1 = normal
# -1 = anomaly

df[
    "is_anomaly"
] = (
    df[
        "isolation_forest_prediction"
    ]
    == -1
).astype("int8")


# ============================================================
# ANOMALY SCORE
# ============================================================
#
# decision_function:
#
# positive -> more normal
# negative -> more anomalous
#
# We also create a normalized anomaly strength.
# Higher value = stronger anomaly.
# ============================================================

score_min = float(
    np.nanmin(scores)
)

score_max = float(
    np.nanmax(scores)
)


if score_max > score_min:

    anomaly_strength = (
        score_max - scores
    ) / (
        score_max - score_min
    )

else:

    anomaly_strength = np.zeros(
        len(scores),
        dtype="float32"
    )


df[
    "anomaly_strength"
] = anomaly_strength.astype(
    "float32"
)


# ============================================================
# SEVERITY
# ============================================================
#
# Instead of arbitrary absolute score values, use the
# anomaly strength distribution.
#
# This is more robust because Isolation Forest score ranges
# can vary between datasets/models.
# ============================================================

anomaly_strength_values = df.loc[
    df["is_anomaly"] == 1,
    "anomaly_strength"
]


if len(anomaly_strength_values) > 0:

    high_threshold = float(
        anomaly_strength_values.quantile(
            0.75
        )
    )

    extreme_threshold = float(
        anomaly_strength_values.quantile(
            0.95
        )
    )

else:

    high_threshold = 0.70

    extreme_threshold = 0.90


df[
    "anomaly_severity"
] = "NORMAL"


anomaly_mask = (
    df["is_anomaly"] == 1
)


df.loc[
    anomaly_mask,
    "anomaly_severity"
] = "MEDIUM"


df.loc[
    anomaly_mask
    &
    (
        df["anomaly_strength"]
        >= high_threshold
    ),
    "anomaly_severity"
] = "HIGH"


df.loc[
    anomaly_mask
    &
    (
        df["anomaly_strength"]
        >= extreme_threshold
    ),
    "anomaly_severity"
] = "EXTREME"


# ============================================================
# ANOMALY TYPE
# ============================================================
#
# This explains the physical variables associated with an
# anomaly.
#
# It does NOT determine whether the observation is anomalous.
#
# Isolation Forest determines that.
# ============================================================

print("\nClassifying anomaly types...")


type_series = pd.Series(
    "MULTIVARIATE_ANOMALY",
    index=df.index,
    dtype="object"
)


# ------------------------------------------------------------
# Only classify physical anomaly types for observations
# identified as anomalies.
# ------------------------------------------------------------

anomaly_indices = df.index[
    df["is_anomaly"] == 1
]


# Start with empty strings
type_series.loc[
    anomaly_indices
] = ""


# ------------------------------------------------------------
# SST anomaly
# ------------------------------------------------------------

mask = (

    (df["is_anomaly"] == 1)

    &

    df["sst_anomaly"].notna()

    &

    (
        df["sst_anomaly"].abs()
        >= SST_ANOMALY_THRESHOLD
    )

)


type_series.loc[mask] = (
    type_series.loc[mask]
    + "TEMPERATURE_ANOMALY|"
)


# ------------------------------------------------------------
# Salinity
# ------------------------------------------------------------

mask = (

    (df["is_anomaly"] == 1)

    &

    df["salinity"].notna()

    &

    (
        df["salinity"]
        .sub(35.0)
        .abs()
        >= SALINITY_DEVIATION_THRESHOLD
    )

)


type_series.loc[mask] = (
    type_series.loc[mask]
    + "SALINITY_ANOMALY|"
)


# ------------------------------------------------------------
# Wave
# ------------------------------------------------------------

mask = (

    (df["is_anomaly"] == 1)

    &

    df["wave_height"].notna()

    &

    (
        df["wave_height"]
        >= WAVE_HEIGHT_THRESHOLD
    )

)


type_series.loc[mask] = (
    type_series.loc[mask]
    + "HIGH_WAVE|"
)


# ------------------------------------------------------------
# Wind
# ------------------------------------------------------------

mask = (

    (df["is_anomaly"] == 1)

    &

    df["wind_speed"].notna()

    &

    (
        df["wind_speed"]
        >= WIND_SPEED_THRESHOLD
    )

)


type_series.loc[mask] = (
    type_series.loc[mask]
    + "STRONG_WIND|"
)


# ------------------------------------------------------------
# Current
# ------------------------------------------------------------

mask = (

    (df["is_anomaly"] == 1)

    &

    df["eastward_current"].notna()

    &

    (
        df["eastward_current"].abs()
        >= CURRENT_SPEED_THRESHOLD
    )

)


type_series.loc[mask] = (
    type_series.loc[mask]
    + "STRONG_CURRENT|"
)


# ============================================================
# CLEAN ANOMALY TYPES
# ============================================================

type_series = (
    type_series
    .str.rstrip("|")
)


# If anomaly has no explicit physical category,
# classify it as multivariate anomaly.

empty_mask = (

    (df["is_anomaly"] == 1)

    &

    (
        type_series
        .str.len()
        == 0
    )

)


type_series.loc[
    empty_mask
] = "MULTIVARIATE_ANOMALY"


# Normal observations
type_series.loc[
    df["is_anomaly"] == 0
] = "NORMAL"


df[
    "anomaly_type"
] = type_series


# ============================================================
# DATA QUALITY / ANOMALY INTERACTION
# ============================================================
#
# Important for your research:
#
# An anomaly detected in a low-quality observation should
# be treated differently from an anomaly supported by
# multiple sources.
# ============================================================

df[
    "anomaly_confidence"
] = "NORMAL"


# Strong anomaly + good data
mask = (

    (df["is_anomaly"] == 1)

    &

    (
        df["data_quality_level"]
        == "GOOD"
    )

)


df.loc[
    mask,
    "anomaly_confidence"
] = "HIGH"


# Strong anomaly + moderate data
mask = (

    (df["is_anomaly"] == 1)

    &

    (
        df["data_quality_level"]
        == "MODERATE"
    )

)


df.loc[
    mask,
    "anomaly_confidence"
] = "MEDIUM"


# Anomaly with low data availability
mask = (

    (df["is_anomaly"] == 1)

    &

    (
        df["data_quality_level"]
        == "LOW"
    )

)


df.loc[
    mask,
    "anomaly_confidence"
] = "LOW"


# ============================================================
# REMOVE INTERNAL MODEL PREDICTION
# ============================================================

df.drop(
    columns=[
        "isolation_forest_prediction"
    ],
    inplace=True
)


# ============================================================
# DATA TYPES
# ============================================================

df["latitude"] = df[
    "latitude"
].astype("float32")


df["longitude"] = df[
    "longitude"
].astype("float32")


df["is_anomaly"] = df[
    "is_anomaly"
].astype("int8")


df["isolation_forest_score"] = df[
    "isolation_forest_score"
].astype("float32")


df["anomaly_strength"] = df[
    "anomaly_strength"
].astype("float32")


# ============================================================
# SAVE
# ============================================================

print("\nSaving anomaly dataset...")


df.to_parquet(
    OUTPUT,
    compression="zstd",
    index=False
)


print(
    "✓ Output saved"
)


# ============================================================
# VALIDATION
# ============================================================

print("\n" + "=" * 70)
print("ISOLATION FOREST VALIDATION")
print("=" * 70)


output_rows = len(df)


print(
    "\nInput rows :",
    f"{input_rows:,}"
)


print(
    "Output rows:",
    f"{output_rows:,}"
)


if input_rows == output_rows:

    print(
        "✓ Row count preserved"
    )

else:

    print(
        "⚠ WARNING: Row count changed"
    )


# ============================================================
# ANOMALY STATISTICS
# ============================================================

total_anomalies = int(
    df["is_anomaly"].sum()
)


normal_count = (
    len(df)
    -
    total_anomalies
)


anomaly_percentage = (

    total_anomalies
    /
    len(df)

) * 100


print("\nAnomaly statistics:")


print(
    f"  Normal:   "
    f"{normal_count:,}"
)


print(
    f"  Anomaly:  "
    f"{total_anomalies:,}"
)


print(
    f"  Anomaly %:"
    f" {anomaly_percentage:.2f}%"
)


# ============================================================
# SEVERITY DISTRIBUTION
# ============================================================

print("\nAnomaly severity:")


severity_counts = (
    df[
        "anomaly_severity"
    ]
    .value_counts()
)


for severity, count in (
    severity_counts.items()
):

    print(
        f"  {severity:<10}"
        f"{count:,}"
    )


# ============================================================
# ANOMALY TYPE DISTRIBUTION
# ============================================================

print("\nAnomaly types:")


type_counts = (
    df[
        "anomaly_type"
    ]
    .value_counts()
)


for anomaly_type, count in (
    type_counts.head(20).items()
):

    print(
        f"  {anomaly_type:<45}"
        f"{count:,}"
    )


# ============================================================
# ANOMALY CONFIDENCE
# ============================================================

print("\nAnomaly confidence:")


confidence_counts = (
    df[
        "anomaly_confidence"
    ]
    .value_counts()
)


for confidence, count in (
    confidence_counts.items()
):

    print(
        f"  {confidence:<10}"
        f"{count:,}"
    )


# ============================================================
# DATA QUALITY VS ANOMALY
# ============================================================

print(
    "\nAnomalies by data quality:"
)


quality_anomalies = con.execute(
    f"""
    SELECT

        data_quality_level,

        COUNT(*) AS total_records,

        SUM(is_anomaly) AS anomalies,

        ROUND(
            100.0 * SUM(is_anomaly)
            / COUNT(*),
            2
        ) AS anomaly_percentage

    FROM read_parquet('{OUTPUT}')

    GROUP BY data_quality_level

    ORDER BY data_quality_level
    """
).fetchall()


for row in quality_anomalies:

    quality = row[0]

    total = row[1]

    anomalies = row[2]

    percentage = row[3]

    print(
        f"  {quality:<10}"
        f" Total: {total:,}"
        f"  Anomalies: {anomalies:,}"
        f"  ({percentage:.2f}%)"
    )


# ============================================================
# CHECK FOR RISK FEATURES
# ============================================================

print(
    "\nPipeline separation check:"
)


output_metadata = con.execute(
    f"""
    DESCRIBE
    SELECT *
    FROM read_parquet('{OUTPUT}')
    """
).fetchall()

output_columns = [
    row[0]
    for row in output_metadata
]


if "ocean_risk_score" in output_columns:

    print(
        "✗ ERROR: ocean_risk_score found"
    )

else:

    print(
        "✓ ocean_risk_score not present"
    )


if "ocean_risk_level" in output_columns:

    print(
        "✗ ERROR: ocean_risk_level found"
    )

else:

    print(
        "✓ ocean_risk_level not present"
    )


# ============================================================
# OUTPUT COLUMNS
# ============================================================

print("\nOutput columns:")


for column in output_columns:

    print(
        " ",
        column
    )


# ============================================================
# CLOSE DUCKDB
# ============================================================

con.close()


# ============================================================
# FINAL
# ============================================================

print("\n" + "=" * 70)
print("ISOLATION FOREST COMPLETE")
print("=" * 70)


print("\nOutput:")
print(OUTPUT)


print("\nRows:")
print(
    f"{output_rows:,}"
)


print("\nAnomalies:")
print(
    f"{total_anomalies:,}"
)


print(
    "\nAnomaly percentage:"
    f" {anomaly_percentage:.2f}%"
)


print("\nPipeline:")


print(
    "Fusion"
    " → Feature Engineering"
    " → Isolation Forest"
    " → DBSCAN"
    " → Anomaly Validation"
    " → Prediction"
    " → Risk Engine"
    " → Digital Twin"
)


print("\nDone.")