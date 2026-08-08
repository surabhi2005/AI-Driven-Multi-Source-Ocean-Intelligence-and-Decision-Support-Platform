import os
import duckdb
import pandas as pd
import numpy as np


PROJECT_ROOT = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "..",
        ".."
    )
)

PROCESSED = os.path.join(
    PROJECT_ROOT,
    "processed"
)

ISOLATION_INPUT = os.path.join(
    PROCESSED,
    "anomaly_isolation_forest.parquet"
)

DBSCAN_INPUT = os.path.join(
    PROCESSED,
    "anomaly_dbscan.parquet"
)

OUTPUT = os.path.join(
    PROCESSED,
    "validated_anomalies.parquet"
)

MEMORY_LIMIT = "2GB"
THREADS = 4


print("=" * 70)
print("OCEAN DIGITAL TWIN - ANOMALY VALIDATION")
print("=" * 70)

print("\nIsolation Forest:")
print(ISOLATION_INPUT)

print("\nDBSCAN:")
print(DBSCAN_INPUT)

print("\nOutput:")
print(OUTPUT)


if not os.path.isdir(PROCESSED):
    raise FileNotFoundError(
        f"Processed directory not found:\n{PROCESSED}"
    )


if not os.path.isfile(ISOLATION_INPUT):
    raise FileNotFoundError(
        f"Isolation Forest dataset not found:\n{ISOLATION_INPUT}"
    )


if not os.path.isfile(DBSCAN_INPUT):
    raise FileNotFoundError(
        f"DBSCAN dataset not found:\n{DBSCAN_INPUT}"
    )


print("\n✓ Isolation Forest dataset found")
print("✓ DBSCAN dataset found")


con = duckdb.connect()

con.execute(
    f"SET memory_limit='{MEMORY_LIMIT}'"
)

con.execute(
    f"SET threads={THREADS}"
)

print("\nDuckDB configuration")
print("Memory:", MEMORY_LIMIT)
print("Threads:", THREADS)


print("\nChecking datasets...")


if_metadata = con.execute(
    f"""
    SELECT *
    FROM read_parquet('{ISOLATION_INPUT}')
    LIMIT 0
    """
).fetchdf()

dbscan_metadata = con.execute(
    f"""
    SELECT *
    FROM read_parquet('{DBSCAN_INPUT}')
    LIMIT 0
    """
).fetchdf()


if_columns = list(
    if_metadata.columns
)

dbscan_columns = list(
    dbscan_metadata.columns
)


required_if = [
    "time",
    "latitude",
    "longitude",
    "data_quality_level",
    "isolation_forest_score",
    "is_anomaly",
    "anomaly_strength",
    "anomaly_severity",
    "anomaly_type",
    "anomaly_confidence"
]


required_dbscan = [
    "time",
    "latitude",
    "longitude",
    "dbscan_cluster",
    "dbscan_anomaly",
    "dbscan_distance",
    "dbscan_severity",
    "dbscan_anomaly_type"
]


missing_if = [
    column
    for column in required_if
    if column not in if_columns
]


missing_dbscan = [
    column
    for column in required_dbscan
    if column not in dbscan_columns
]


if missing_if:

    print("\nMissing Isolation Forest columns:")

    for column in missing_if:
        print(" ", column)

    con.close()

    raise ValueError(
        "Isolation Forest output is missing required columns."
    )


if missing_dbscan:

    print("\nMissing DBSCAN columns:")

    for column in missing_dbscan:
        print(" ", column)

    con.close()

    raise ValueError(
        "DBSCAN output is missing required columns."
    )


print("✓ Isolation Forest columns verified")
print("✓ DBSCAN columns verified")


if "ocean_risk_score" in if_columns:
    raise ValueError(
        "ocean_risk_score must not be present in anomaly validation input."
    )


if "ocean_risk_level" in if_columns:
    raise ValueError(
        "ocean_risk_level must not be present in anomaly validation input."
    )


if "ocean_risk_score" in dbscan_columns:
    raise ValueError(
        "ocean_risk_score must not be present in DBSCAN input."
    )


if "ocean_risk_level" in dbscan_columns:
    raise ValueError(
        "ocean_risk_level must not be present in DBSCAN input."
    )


print("✓ Risk features excluded")


if_rows = con.execute(
    f"""
    SELECT COUNT(*)
    FROM read_parquet('{ISOLATION_INPUT}')
    """
).fetchone()[0]


dbscan_rows = con.execute(
    f"""
    SELECT COUNT(*)
    FROM read_parquet('{DBSCAN_INPUT}')
    """
).fetchone()[0]


print("\nDataset sizes:")

print(
    "Isolation Forest rows:",
    f"{if_rows:,}"
)

print(
    "DBSCAN rows:",
    f"{dbscan_rows:,}"
)


if if_rows != dbscan_rows:

    con.close()

    raise ValueError(
        "Isolation Forest and DBSCAN row counts do not match."
    )


print("✓ Row counts match")


print("\nCreating row alignment...")


query = f"""
WITH isolation AS
(
    SELECT
        ROW_NUMBER() OVER () AS row_id,
        time,
        latitude,
        longitude,
        data_quality_level,

        isolation_forest_score,
        is_anomaly AS isolation_forest_anomaly,
        anomaly_strength AS isolation_forest_strength,
        anomaly_severity AS isolation_forest_severity,
        anomaly_type AS isolation_forest_type,
        anomaly_confidence AS isolation_forest_confidence

    FROM read_parquet('{ISOLATION_INPUT}')
),

dbscan AS
(
    SELECT
        ROW_NUMBER() OVER () AS row_id,

        dbscan_cluster,
        dbscan_anomaly,
        dbscan_distance,
        dbscan_severity,
        dbscan_anomaly_type

    FROM read_parquet('{DBSCAN_INPUT}')
)

SELECT

    isolation.row_id,

    isolation.time,
    isolation.latitude,
    isolation.longitude,
    isolation.data_quality_level,

    isolation.isolation_forest_score,
    isolation.isolation_forest_anomaly,
    isolation.isolation_forest_strength,
    isolation.isolation_forest_severity,
    isolation.isolation_forest_type,
    isolation.isolation_forest_confidence,

    dbscan.dbscan_cluster,
    dbscan.dbscan_anomaly,
    dbscan.dbscan_distance,
    dbscan.dbscan_severity,
    dbscan.dbscan_anomaly_type

FROM isolation

INNER JOIN dbscan
    ON isolation.row_id = dbscan.row_id

ORDER BY isolation.row_id
"""


print("\nCombining anomaly models...")

df = con.execute(query).fetchdf()


print(
    "Rows combined:",
    f"{len(df):,}"
)


if len(df) != if_rows:

    con.close()

    raise ValueError(
        "Combined dataset row count does not match input."
    )


print("✓ Isolation Forest + DBSCAN aligned")


print("\nCalculating model agreement...")


df["model_agreement"] = np.select(
    [
        (
            (df["isolation_forest_anomaly"] == 1)
            &
            (df["dbscan_anomaly"] == 1)
        ),

        (
            (df["isolation_forest_anomaly"] == 1)
            |
            (df["dbscan_anomaly"] == 1)
        )
    ],
    [
        "BOTH_MODELS",
        "SINGLE_MODEL"
    ],
    default="NO_MODEL"
)


df["validated_anomaly"] = (
    (
        (df["isolation_forest_anomaly"] == 1)
        &
        (df["dbscan_anomaly"] == 1)
    )
    |
    (
        (df["isolation_forest_anomaly"] == 1)
        &
        (df["data_quality_level"] == "GOOD")
    )
    |
    (
        (df["dbscan_anomaly"] == 1)
        &
        (df["data_quality_level"] == "GOOD")
    )
).astype("int8")


print("✓ Model agreement calculated")


print("\nCalculating anomaly confidence...")


def calculate_confidence(row):

    if row["validated_anomaly"] == 0:
        return "NORMAL"

    if (
        row["isolation_forest_anomaly"] == 1
        and row["dbscan_anomaly"] == 1
    ):

        if row["data_quality_level"] == "GOOD":
            return "VERY_HIGH"

        return "HIGH"

    if row["data_quality_level"] == "GOOD":
        return "HIGH"

    if row["data_quality_level"] == "MODERATE":
        return "MEDIUM"

    return "LOW"


df["validated_anomaly_confidence"] = df.apply(
    calculate_confidence,
    axis=1
)


print("✓ Confidence calculated")


print("\nCalculating validated severity...")


def calculate_severity(row):

    if row["validated_anomaly"] == 0:
        return "NORMAL"

    severities = {
        "NORMAL": 0,
        "LOW": 1,
        "MEDIUM": 2,
        "HIGH": 3,
        "EXTREME": 4
    }

    if_severity = severities.get(
        str(row["isolation_forest_severity"]),
        0
    )

    dbscan_severity = severities.get(
        str(row["dbscan_severity"]),
        0
    )

    strongest = max(
        if_severity,
        dbscan_severity
    )

    if strongest >= 4:
        return "EXTREME"

    if strongest >= 3:
        return "HIGH"

    if strongest >= 2:
        return "MEDIUM"

    return "LOW"


df["validated_anomaly_severity"] = df.apply(
    calculate_severity,
    axis=1
)


print("✓ Severity calculated")


print("\nCombining anomaly types...")


def combine_anomaly_types(row):

    types = []

    if (
        row["isolation_forest_anomaly"] == 1
        and row["isolation_forest_type"] != "NORMAL"
    ):

        types.append(
            str(row["isolation_forest_type"])
        )

    if (
        row["dbscan_anomaly"] == 1
        and row["dbscan_anomaly_type"] != "NORMAL"
    ):

        types.append(
            str(row["dbscan_anomaly_type"])
        )


    final_types = []

    for value in types:

        for anomaly_type in value.split("|"):

            if (
                anomaly_type not in final_types
                and anomaly_type != "NORMAL"
            ):

                final_types.append(
                    anomaly_type
                )


    if not final_types:

        if row["validated_anomaly"] == 1:
            return "MULTIVARIATE_ANOMALY"

        return "NORMAL"


    return "|".join(final_types)


df["validated_anomaly_type"] = df.apply(
    combine_anomaly_types,
    axis=1
)


print("✓ Anomaly types combined")


print("\nCalculating validation score...")


df["validation_score"] = (
    (
        df["isolation_forest_anomaly"].astype(float)
        +
        df["dbscan_anomaly"].astype(float)
    )
    / 2.0
)


df["validation_score"] = (
    df["validation_score"]
    .astype("float32")
)


print("✓ Validation score calculated")


print("\nCleaning output...")


df = df.drop(
    columns=[
        "row_id"
    ]
)


df["latitude"] = df[
    "latitude"
].astype("float32")


df["longitude"] = df[
    "longitude"
].astype("float32")


df["isolation_forest_score"] = df[
    "isolation_forest_score"
].astype("float32")


df["isolation_forest_anomaly"] = df[
    "isolation_forest_anomaly"
].astype("int8")


df["dbscan_anomaly"] = df[
    "dbscan_anomaly"
].astype("int8")


df["dbscan_cluster"] = df[
    "dbscan_cluster"
].astype("int32")


df["dbscan_distance"] = df[
    "dbscan_distance"
].astype("float32")


df["validated_anomaly"] = df[
    "validated_anomaly"
].astype("int8")


print("✓ Output prepared")


print("\nSaving validated anomaly dataset...")


df.to_parquet(
    OUTPUT,
    compression="zstd",
    index=False
)


print("✓ Output saved")


print("\n" + "=" * 70)
print("ANOMALY VALIDATION")
print("=" * 70)


output_rows = len(df)


print("\nInput rows:")
print(f"{if_rows:,}")


print("\nOutput rows:")
print(f"{output_rows:,}")


if output_rows == if_rows:
    print("✓ Row count preserved")
else:
    print("✗ Row count changed")


both_models = int(
    (
        (df["isolation_forest_anomaly"] == 1)
        &
        (df["dbscan_anomaly"] == 1)
    ).sum()
)


if_only = int(
    (
        (df["isolation_forest_anomaly"] == 1)
        &
        (df["dbscan_anomaly"] == 0)
    ).sum()
)


dbscan_only = int(
    (
        (df["isolation_forest_anomaly"] == 0)
        &
        (df["dbscan_anomaly"] == 1)
    ).sum()
)


validated = int(
    df["validated_anomaly"].sum()
)


normal = (
    output_rows - validated
)


print("\nModel comparison:")

print(
    "Isolation Forest anomalies:",
    f"{int(df['isolation_forest_anomaly'].sum()):,}"
)

print(
    "DBSCAN anomalies:",
    f"{int(df['dbscan_anomaly'].sum()):,}"
)

print(
    "Both models:",
    f"{both_models:,}"
)

print(
    "Isolation Forest only:",
    f"{if_only:,}"
)

print(
    "DBSCAN only:",
    f"{dbscan_only:,}"
)


print("\nValidated anomalies:")
print(
    f"{validated:,}"
)


print("\nValidated normal:")
print(
    f"{normal:,}"
)


validated_percentage = (
    validated / output_rows
) * 100


print(
    "\nValidated anomaly percentage:",
    f"{validated_percentage:.2f}%"
)


print("\nModel agreement:")


agreement_counts = (
    df["model_agreement"]
    .value_counts()
)


for name, count in agreement_counts.items():

    print(
        f"  {name}: {count:,}"
    )


print("\nValidated confidence:")


confidence_counts = (
    df["validated_anomaly_confidence"]
    .value_counts()
)


for name, count in confidence_counts.items():

    print(
        f"  {name}: {count:,}"
    )


print("\nValidated severity:")


severity_counts = (
    df["validated_anomaly_severity"]
    .value_counts()
)


for name, count in severity_counts.items():

    print(
        f"  {name}: {count:,}"
    )


print("\nValidated anomaly types:")


type_counts = (
    df[
        df["validated_anomaly"] == 1
    ]["validated_anomaly_type"]
    .value_counts()
)


for name, count in type_counts.head(20).items():

    print(
        f"  {name}: {count:,}"
    )


print("\nChecking risk separation...")


output_columns = list(
    df.columns
)


if "ocean_risk_score" in output_columns:

    raise ValueError(
        "ocean_risk_score found in validation output."
    )


if "ocean_risk_level" in output_columns:

    raise ValueError(
        "ocean_risk_level found in validation output."
    )


print("✓ ocean_risk_score not present")
print("✓ ocean_risk_level not present")


print("\nOutput columns:")


for column in df.columns:

    print(
        " ",
        column
    )


con.close()


print("\n" + "=" * 70)
print("ANOMALY VALIDATION COMPLETE")
print("=" * 70)


print("\nOutput:")
print(OUTPUT)


print("\nRows:")
print(
    f"{len(df):,}"
)


print("\nValidated anomalies:")
print(
    f"{validated:,}"
)


print("\nValidated anomaly percentage:")
print(
    f"{validated_percentage:.2f}%"
)


print("\nNext stage:")
print(
    "Prediction"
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