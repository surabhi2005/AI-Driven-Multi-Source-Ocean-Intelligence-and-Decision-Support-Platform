"""
Loads processed/predictions/ocean_predictions.parquet into PostgreSQL.
Run from the backend/ directory with venv activated:
    python scripts/load_predictions_to_db.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus

# ── paths ──────────────────────────────────────────────────
SCRIPT_DIR   = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[1]
PARQUET_FILE = PROJECT_ROOT / "processed" / "predictions" / "ocean_predictions.parquet"

# ── database ───────────────────────────────────────────────
DB_USER     = "postgres"
DB_PASSWORD = quote_plus("2305")
DB_HOST     = "127.0.0.1"
DB_PORT     = "5432"
DB_NAME     = "ocean_platform"

ENGINE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

CHUNK_SIZE = 10_000   # rows per insert batch


def main() -> None:
    print("=" * 55)
    print("LOAD OCEAN PREDICTIONS → POSTGRESQL")
    print("=" * 55)

    if not PARQUET_FILE.exists():
        print(f"ERROR: parquet not found: {PARQUET_FILE}")
        sys.exit(1)

    print(f"Reading {PARQUET_FILE}")
    df = pd.read_parquet(PARQUET_FILE)

    # clean up types
    df["time"]        = pd.to_datetime(df["time"],        errors="coerce")
    df["origin_time"] = pd.to_datetime(df["origin_time"], errors="coerce")

    # replace NaN with None so PostgreSQL stores NULL not NaN
    df = df.replace({np.nan: None})

    print(f"Rows to load : {len(df):,}")
    print(f"Columns      : {list(df.columns)}")

    engine = create_engine(ENGINE_URL)

    # create table if it doesn't exist (matches OceanPrediction model)
    create_sql = """
    CREATE TABLE IF NOT EXISTS ocean_predictions (
        id                 SERIAL PRIMARY KEY,
        origin_time        TIMESTAMP,
        time               TIMESTAMP,
        latitude           FLOAT,
        longitude          FLOAT,
        sst_current        FLOAT,
        sst_actual         FLOAT,
        sst_predicted      FLOAT,
        prediction_horizon INTEGER,
        prediction_error   FLOAT,
        model_name         VARCHAR(50),
        confidence         FLOAT,
        source             VARCHAR(20)
    );
    CREATE INDEX IF NOT EXISTS ix_ocean_predictions_time
        ON ocean_predictions (time);
    CREATE INDEX IF NOT EXISTS ix_ocean_predictions_source
        ON ocean_predictions (source);
    CREATE INDEX IF NOT EXISTS ix_ocean_predictions_horizon
        ON ocean_predictions (prediction_horizon);
    """

    with engine.connect() as conn:
        # drop existing data so we don't duplicate on re-runs
        conn.execute(text("TRUNCATE TABLE ocean_predictions RESTART IDENTITY;"))
        conn.commit()
        print("Existing rows cleared")

    # load in chunks to avoid memory spikes
    total_loaded = 0
    for i in range(0, len(df), CHUNK_SIZE):
        chunk = df.iloc[i: i + CHUNK_SIZE]
        chunk.to_sql(
            "ocean_predictions",
            engine,
            if_exists="append",
            index=False,
            method="multi",
        )
        total_loaded += len(chunk)
        print(f"  Loaded {total_loaded:,} / {len(df):,} rows", end="\r")

    print(f"\nDone — {total_loaded:,} rows loaded into ocean_predictions")

    # quick verification
    with engine.connect() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM ocean_predictions")).scalar()
        sources = conn.execute(
            text("SELECT source, COUNT(*) FROM ocean_predictions GROUP BY source")
        ).fetchall()
        horizons = conn.execute(
            text("SELECT prediction_horizon, COUNT(*) FROM ocean_predictions GROUP BY prediction_horizon ORDER BY 1")
        ).fetchall()

    print(f"\nVerification:")
    print(f"  Total rows : {count:,}")
    print(f"  By source  : {dict(sources)}")
    print(f"  By horizon : {dict(horizons)}")


if __name__ == "__main__":
    main()
