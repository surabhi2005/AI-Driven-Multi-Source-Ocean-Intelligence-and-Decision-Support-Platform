"""
Loads processed/validated_anomalies.parquet into PostgreSQL.
Also derives and loads anomaly_events and ocean_summary tables.
Run from the backend/ directory with venv activated:
python scripts/load_anomalies_to_db.py
"""

import sys
import os
from pathlib import Path
from urllib.parse import quote_plus

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


# Load environment variables
load_dotenv()


# File paths
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[1]
PARQUET_FILE = PROJECT_ROOT / "processed" / "validated_anomalies.parquet"


# Database configuration from .env
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = quote_plus(os.getenv("DB_PASSWORD", ""))
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "ocean_platform")


# SQLAlchemy connection URL
ENGINE_URL = (
    f"postgresql://{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

CHUNK_SIZE = 10_000


def main() -> None:

    print("=" * 55)
    print("LOAD ANOMALIES → POSTGRESQL")
    print("=" * 55)

    if not PARQUET_FILE.exists():
        print(f"ERROR: parquet not found: {PARQUET_FILE}")
        sys.exit(1)

    print(f"Reading {PARQUET_FILE}")

    df = pd.read_parquet(PARQUET_FILE)

    df["time"] = pd.to_datetime(
        df["time"],
        errors="coerce"
    )

    df = df.replace({np.nan: None})

    print(
        f"Rows: {len(df):,}  |  "
        f"Columns: {list(df.columns)}"
    )

    engine = create_engine(ENGINE_URL)


    # ── 1. validated_anomalies ─────────────────────────────

    print("\n[1/3] Loading validated_anomalies...")

    with engine.connect() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE "
                "validated_anomalies "
                "RESTART IDENTITY;"
            )
        )
        conn.commit()

    total = 0

    for i in range(0, len(df), CHUNK_SIZE):

        chunk = df.iloc[i:i + CHUNK_SIZE]

        chunk.to_sql(
            "validated_anomalies",
            engine,
            if_exists="append",
            index=False,
            method="multi"
        )

        total += len(chunk)

        print(
            f"  {total:,} / {len(df):,}",
            end="\r"
        )

    print(f"\n  Done — {total:,} rows")


    # ── 2. anomaly_events ─────────────────────────────────

    print("\n[2/3] Loading anomaly_events...")

    events = df[df["validated_anomaly"] == 1][
        [
            "time",
            "latitude",
            "longitude",
            "validated_anomaly_type",
            "validated_anomaly_severity",
            "validated_anomaly_confidence",
            "model_agreement",
            "validation_score"
        ]
    ].copy()

    events = events.rename(
        columns={
            "validated_anomaly_type": "anomaly_type",
            "validated_anomaly_severity": "severity",
            "validated_anomaly_confidence": "confidence",
        }
    )

    events["source"] = events["model_agreement"].apply(
        lambda v:
        "both"
        if v == "BOTH_MODELS"
        else "single"
    )

    with engine.connect() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE "
                "anomaly_events "
                "RESTART IDENTITY;"
            )
        )
        conn.commit()

    total = 0

    for i in range(0, len(events), CHUNK_SIZE):

        chunk = events.iloc[i:i + CHUNK_SIZE]

        chunk.to_sql(
            "anomaly_events",
            engine,
            if_exists="append",
            index=False,
            method="multi"
        )

        total += len(chunk)

        print(
            f"  {total:,} / {len(events):,}",
            end="\r"
        )

    print(f"\n  Done — {total:,} rows")


    # ── 3. ocean_summary ──────────────────────────────────

    print("\n[3/3] Loading ocean_summary...")

    FEATURES_FILE = (
        PROJECT_ROOT
        / "processed"
        / "ocean_features.parquet"
    )

    if not FEATURES_FILE.exists():

        print(
            f"  SKIP: ocean_features.parquet "
            f"not found at {FEATURES_FILE}"
        )

    else:

        feat = pd.read_parquet(
            FEATURES_FILE,
            columns=[
                "time",
                "latitude",
                "longitude",
                "sst",
                "sst_anomaly",
                "wave_height",
                "wind_speed"
            ]
        )

        feat["time"] = pd.to_datetime(
            feat["time"],
            errors="coerce"
        )


        # Merge anomaly flags onto features

        merged = feat.merge(
            df[
                [
                    "time",
                    "latitude",
                    "longitude",
                    "isolation_forest_anomaly",
                    "validated_anomaly",
                    "validated_anomaly_severity",
                    "data_quality_level"
                ]
            ],
            on=[
                "time",
                "latitude",
                "longitude"
            ],
            how="left"
        )

        merged["validated_anomaly"] = (
            merged["validated_anomaly"]
            .fillna(0)
            .astype(int)
        )

        merged["isolation_forest_anomaly"] = (
            merged["isolation_forest_anomaly"]
            .fillna(0)
            .astype(int)
        )

        merged["date"] = merged["time"].dt.date


        # Daily ocean summary

        summary = (
            merged
            .groupby(
                [
                    "date",
                    "latitude",
                    "longitude"
                ]
            )
            .agg(
                avg_sst=("sst", "mean"),
                min_sst=("sst", "min"),
                max_sst=("sst", "max"),
                avg_sst_anomaly=(
                    "sst_anomaly",
                    "mean"
                ),
                avg_wave_height=(
                    "wave_height",
                    "mean"
                ),
                max_wave_height=(
                    "wave_height",
                    "max"
                ),
                avg_wind_speed=(
                    "wind_speed",
                    "mean"
                ),
                max_wind_speed=(
                    "wind_speed",
                    "max"
                ),
                total_anomalies=(
                    "isolation_forest_anomaly",
                    "sum"
                ),
                validated_anomalies=(
                    "validated_anomaly",
                    "sum"
                ),
                record_count=(
                    "validated_anomaly",
                    "count"
                ),
            )
            .reset_index()
        )


        # Extreme anomaly count

        extreme = (
            merged[
                merged["validated_anomaly_severity"]
                == "EXTREME"
            ]
            .groupby(
                [
                    "date",
                    "latitude",
                    "longitude"
                ]
            )
            .size()
            .reset_index(
                name="extreme_anomalies"
            )
        )

        summary = summary.merge(
            extreme,
            on=[
                "date",
                "latitude",
                "longitude"
            ],
            how="left"
        )

        summary["extreme_anomalies"] = (
            summary["extreme_anomalies"]
            .fillna(0)
            .astype(int)
        )


        # Data quality mode

        quality_mode = (
            merged
            .groupby(
                [
                    "date",
                    "latitude",
                    "longitude"
                ]
            )["data_quality_level"]
            .agg(
                lambda x:
                x.mode().iloc[0]
                if len(x) > 0
                else None
            )
            .reset_index(
                name="data_quality_level"
            )
        )

        summary = summary.merge(
            quality_mode,
            on=[
                "date",
                "latitude",
                "longitude"
            ],
            how="left"
        )

        summary = summary.replace(
            {np.nan: None}
        )


        # Load ocean summary

        with engine.connect() as conn:
            conn.execute(
                text(
                    "TRUNCATE TABLE "
                    "ocean_summary "
                    "RESTART IDENTITY;"
                )
            )
            conn.commit()

        total = 0

        for i in range(
            0,
            len(summary),
            CHUNK_SIZE
        ):

            chunk = summary.iloc[
                i:i + CHUNK_SIZE
            ]

            chunk.to_sql(
                "ocean_summary",
                engine,
                if_exists="append",
                index=False,
                method="multi"
            )

            total += len(chunk)

            print(
                f"  {total:,} / "
                f"{len(summary):,}",
                end="\r"
            )

        print(
            f"\n  Done — {total:,} rows"
        )


    # ── Verification ───────────────────────────────────────

    print("\nVerification:")

    with engine.connect() as conn:

        for table in [
            "validated_anomalies",
            "anomaly_events",
            "ocean_summary"
        ]:

            count = conn.execute(
                text(
                    f"SELECT COUNT(*) "
                    f"FROM {table}"
                )
            ).scalar()

            print(
                f"  {table:<25} "
                f"{count:,} rows"
            )

    print("\nAll done.")


if __name__ == "__main__":
    main()