from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from pathlib import Path
import pandas as pd
import numpy as np


ocean_bp = Blueprint("ocean", __name__)


# ============================================================
# FILE PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

FEATURES_FILE = (
    PROJECT_ROOT / "processed" / "ocean_features.parquet"
)

ANOMALY_FILE = (
    PROJECT_ROOT / "processed" / "validated_anomalies.parquet"
)


# ============================================================
# COLUMNS
# ============================================================

OCEAN_COLS = [
    "time",
    "latitude",
    "longitude",
    "sst",
    "ocean_temperature",
    "wave_height",
    "wave_period",
    "wind_speed",
    "eastward_current",
    "current_speed",
    "salinity",
    "sea_surface_height",
    "sst_anomaly",
    "data_quality_level",
]


MAP_COLS = [
    "time",
    "latitude",
    "longitude",
    "sst",
    "ocean_temperature",
    "wave_height",
    "current_speed",
    "sst_anomaly",
]


# ============================================================
# READ PARQUET
# ============================================================

def _read(file: Path, columns: list) -> pd.DataFrame:

    if not file.exists():
        raise FileNotFoundError(
            f"Data file not found: {file}"
        )

    df = pd.read_parquet(file)

    existing = [
        column
        for column in columns
        if column in df.columns
    ]

    return df[existing].copy()


# ============================================================
# CLEAN DATA FOR JSON
# ============================================================

def _clean_for_json(df: pd.DataFrame):

    df = df.copy()

    # --------------------------------------------------------
    # Replace infinity with NaN
    # --------------------------------------------------------

    df = df.replace(
        [np.inf, -np.inf],
        np.nan
    )

    # --------------------------------------------------------
    # Convert datetime columns
    # --------------------------------------------------------

    for column in df.columns:

        if pd.api.types.is_datetime64_any_dtype(
            df[column]
        ):

            df[column] = df[column].dt.strftime(
                "%Y-%m-%d %H:%M:%S"
            )

    # --------------------------------------------------------
    # IMPORTANT:
    # Convert dataframe to object dtype FIRST.
    #
    # Otherwise Pandas can keep float NaN values even when
    # using where(..., None).
    # --------------------------------------------------------

    df = df.astype(object)

    # --------------------------------------------------------
    # Convert ALL NaN / NaT values to Python None
    # --------------------------------------------------------

    df = df.where(
        pd.notna(df),
        None
    )

    # --------------------------------------------------------
    # Convert to normal Python dictionaries
    # --------------------------------------------------------

    return df.to_dict(
        orient="records"
    )


# ============================================================
# GET OCEAN DATA
# ============================================================

@ocean_bp.route(
    "/data",
    methods=["GET"]
)
@jwt_required()
def ocean_data():

    try:

        lat = request.args.get(
            "latitude",
            type=float
        )

        lon = request.args.get(
            "longitude",
            type=float
        )

        start_time = request.args.get(
            "start_time",
            type=str
        )

        end_time = request.args.get(
            "end_time",
            type=str
        )

        limit = request.args.get(
            "limit",
            type=int,
            default=500
        )

        # Prevent extremely large requests
        limit = min(max(limit, 1), 5000)

        # ----------------------------------------------------
        # Read data
        # ----------------------------------------------------

        df = _read(
            FEATURES_FILE,
            OCEAN_COLS
        )

        # ----------------------------------------------------
        # Convert time
        # ----------------------------------------------------

        if "time" in df.columns:

            df["time"] = pd.to_datetime(
                df["time"],
                errors="coerce"
            )

        # ----------------------------------------------------
        # Latitude filter
        # ----------------------------------------------------

        if lat is not None:

            df = df[
                df["latitude"] == lat
            ]

        # ----------------------------------------------------
        # Longitude filter
        # ----------------------------------------------------

        if lon is not None:

            df = df[
                df["longitude"] == lon
            ]

        # ----------------------------------------------------
        # Start time
        # ----------------------------------------------------

        if start_time:

            df = df[
                df["time"]
                >= pd.to_datetime(start_time)
            ]

        # ----------------------------------------------------
        # End time
        # ----------------------------------------------------

        if end_time:

            df = df[
                df["time"]
                <= pd.to_datetime(end_time)
            ]

        # ----------------------------------------------------
        # Sort newest first
        # ----------------------------------------------------

        df = (
            df
            .sort_values(
                "time",
                ascending=False
            )
            .head(limit)
        )

        # ----------------------------------------------------
        # Clean JSON
        # ----------------------------------------------------

        records = _clean_for_json(df)

        return jsonify({
            "success": True,
            "count": len(records),
            "data": records
        })

    except Exception as e:

        print(
            "OCEAN DATA ERROR:",
            str(e)
        )

        return jsonify({
            "success": False,
            "message": "Unable to load ocean data",
            "error": str(e)
        }), 500


# ============================================================
# GET OCEAN MAP DATA
# ============================================================

@ocean_bp.route(
    "/map",
    methods=["GET"]
)
@jwt_required()
def ocean_map():

    try:

        lat_min = request.args.get(
            "lat_min",
            type=float
        )

        lat_max = request.args.get(
            "lat_max",
            type=float
        )

        lon_min = request.args.get(
            "lon_min",
            type=float
        )

        lon_max = request.args.get(
            "lon_max",
            type=float
        )

        date = request.args.get(
            "date",
            type=str
        )

        limit = request.args.get(
            "limit",
            type=int,
            default=2000
        )

        # Prevent huge responses
        limit = min(max(limit, 1), 10000)

        # ----------------------------------------------------
        # Read ocean features
        # ----------------------------------------------------

        df = _read(
            FEATURES_FILE,
            MAP_COLS
        )

        # ----------------------------------------------------
        # Convert time
        # ----------------------------------------------------

        if "time" in df.columns:

            df["time"] = pd.to_datetime(
                df["time"],
                errors="coerce"
            )

        # ----------------------------------------------------
        # Load validated anomalies
        # ----------------------------------------------------

        if ANOMALY_FILE.exists():

            anom = pd.read_parquet(
                ANOMALY_FILE,
                columns=[
                    "time",
                    "latitude",
                    "longitude",
                    "validated_anomaly",
                    "validated_anomaly_severity"
                ]
            )

            anom["time"] = pd.to_datetime(
                anom["time"],
                errors="coerce"
            )

            # -----------------------------------------------
            # Merge anomaly information
            # -----------------------------------------------

            df = df.merge(
                anom,
                on=[
                    "time",
                    "latitude",
                    "longitude"
                ],
                how="left"
            )

            # -----------------------------------------------
            # Missing anomaly = normal observation
            # -----------------------------------------------

            df["validated_anomaly"] = (
                pd.to_numeric(
                    df["validated_anomaly"],
                    errors="coerce"
                )
                .fillna(0)
                .astype(int)
            )

            df[
                "validated_anomaly_severity"
            ] = (
                df[
                    "validated_anomaly_severity"
                ]
                .fillna("NORMAL")
            )

        else:

            df["validated_anomaly"] = 0

            df[
                "validated_anomaly_severity"
            ] = "NORMAL"

        # ----------------------------------------------------
        # Date filter
        # ----------------------------------------------------

        if date:

            requested_date = (
                pd.to_datetime(date)
                .date()
            )

            df = df[
                df["time"].dt.date
                == requested_date
            ]

        # ----------------------------------------------------
        # Latitude filters
        # ----------------------------------------------------

        if lat_min is not None:

            df = df[
                df["latitude"] >= lat_min
            ]

        if lat_max is not None:

            df = df[
                df["latitude"] <= lat_max
            ]

        # ----------------------------------------------------
        # Longitude filters
        # ----------------------------------------------------

        if lon_min is not None:

            df = df[
                df["longitude"] >= lon_min
            ]

        if lon_max is not None:

            df = df[
                df["longitude"] <= lon_max
            ]

        # ----------------------------------------------------
        # Limit results
        # ----------------------------------------------------

        df = df.head(limit)

        # ----------------------------------------------------
        # Clean data
        # ----------------------------------------------------

        records = _clean_for_json(df)

        # ----------------------------------------------------
        # Return JSON
        # ----------------------------------------------------

        return jsonify({
            "success": True,
            "count": len(records),
            "data": records
        })

    except Exception as e:

        print(
            "OCEAN MAP ERROR:",
            str(e)
        )

        return jsonify({
            "success": False,
            "message": "Unable to load ocean map data",
            "error": str(e)
        }), 500