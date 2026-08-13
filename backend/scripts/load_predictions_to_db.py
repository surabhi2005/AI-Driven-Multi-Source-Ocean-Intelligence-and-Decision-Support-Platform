"""
Loads processed/predictions/ocean_predictions.parquet into PostgreSQL.
Run from the backend/ directory with venv activated:
python scripts/load_predictions_to_db.py
"""

import sys
import os
from pathlib import Path
from urllib.parse import quote_plus

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


# ============================================================
# Load environment variables
# ============================================================

load_dotenv()


# ============================================================
# Paths
# ============================================================

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[1]

PARQUET_FILE = (
    PROJECT_ROOT
    / "processed"
    / "predictions"
    / "ocean_predictions.parquet"
)


# ============================================================
# Database Configuration
# ============================================================

DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = quote_plus(os.getenv("DB_PASSWORD", ""))
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "ocean_platform")


# ============================================================
# SQLAlchemy Connection
# ============================================================

ENGINE_URL = (
    f"postgresql://{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

CHUNK_SIZE = 10_000


def main() -> None:

    print("=" * 55)
    print("LOAD OCEAN PREDICTIONS → POSTGRESQL")
    print("=" * 55)


    # ========================================================
    # Check parquet file
    # ========================================================

    if not PARQUET_FILE.exists():

        print(
            f"ERROR: parquet not found: "
            f"{PARQUET_FILE}"
        )

        sys.exit(1)


    print(f"Reading {PARQUET_FILE}")

    df = pd.read_parquet(PARQUET_FILE)


    # ========================================================
    # Clean data types
    # ========================================================

    df["time"] = pd.to_datetime(
        df["time"],
        errors="coerce"
    )

    df["origin_time"] = pd.to_datetime(
        df["origin_time"],
        errors="coerce"
    )


    # Replace NaN with None
    # so PostgreSQL stores NULL instead of NaN

    df = df.replace({np.nan: None})


    print(
        f"Rows to load : {len(df):,}"
    )

    print(
        f"Columns      : {list(df.columns)}"
    )


    # ========================================================
    # Create SQLAlchemy engine
    # ========================================================

    engine = create_engine(ENGINE_URL)


    # ========================================================
    # Create table if it doesn't exist
    # ========================================================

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


    # Execute table creation

    with engine.connect() as conn:

        conn.execute(
            text(create_sql)
        )

        conn.commit()

        print(
            "ocean_predictions table "
            "checked/created"
        )


    # ========================================================
    # Clear existing data
    # ========================================================

    with engine.connect() as conn:

        conn.execute(
            text(
                "TRUNCATE TABLE "
                "ocean_predictions "
                "RESTART IDENTITY;"
            )
        )

        conn.commit()

        print(
            "Existing rows cleared"
        )


    # ========================================================
    # Load data in chunks
    # ========================================================

    total_loaded = 0

    for i in range(
        0,
        len(df),
        CHUNK_SIZE
    ):

        chunk = df.iloc[
            i:i + CHUNK_SIZE
        ]

        chunk.to_sql(
            "ocean_predictions",
            engine,
            if_exists="append",
            index=False,
            method="multi",
        )

        total_loaded += len(chunk)

        print(
            f"  Loaded "
            f"{total_loaded:,} / "
            f"{len(df):,} rows",
            end="\r"
        )


    print(
        f"\nDone — "
        f"{total_loaded:,} rows loaded "
        f"into ocean_predictions"
    )


    # ========================================================
    # Verification
    # ========================================================

    with engine.connect() as conn:

        count = conn.execute(
            text(
                "SELECT COUNT(*) "
                "FROM ocean_predictions"
            )
        ).scalar()


        sources = conn.execute(
            text(
                "SELECT source, COUNT(*) "
                "FROM ocean_predictions "
                "GROUP BY source"
            )
        ).fetchall()


        horizons = conn.execute(
            text(
                "SELECT prediction_horizon, COUNT(*) "
                "FROM ocean_predictions "
                "GROUP BY prediction_horizon "
                "ORDER BY 1"
            )
        ).fetchall()


    print("\nVerification:")

    print(
        f"  Total rows : {count:,}"
    )

    print(
        f"  By source  : {dict(sources)}"
    )

    print(
        f"  By horizon : {dict(horizons)}"
    )


    print(
        "\nAll done."
    )


if __name__ == "__main__":
    main()