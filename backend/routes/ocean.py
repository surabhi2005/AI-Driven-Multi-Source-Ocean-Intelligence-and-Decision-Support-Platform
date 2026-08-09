from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from pathlib import Path
import pandas as pd

ocean_bp = Blueprint("ocean", __name__)

PROJECT_ROOT  = Path(__file__).resolve().parents[2]
FEATURES_FILE = PROJECT_ROOT / "processed" / "ocean_features.parquet"
ANOMALY_FILE  = PROJECT_ROOT / "processed" / "validated_anomalies.parquet"

OCEAN_COLS = [
    "time", "latitude", "longitude", "sst", "ocean_temperature",
    "wave_height", "wave_period", "wind_speed", "eastward_current",
    "current_speed", "salinity", "sea_surface_height",
    "sst_anomaly", "data_quality_level",
]

MAP_COLS = [
    "time", "latitude", "longitude", "sst", "ocean_temperature",
    "wave_height", "current_speed", "sst_anomaly",
]


def _read(file: Path, columns: list) -> pd.DataFrame:
    all_cols = pd.read_parquet(file, columns=["time"]).index  # just to open
    df = pd.read_parquet(file)
    existing = [c for c in columns if c in df.columns]
    return df[existing]


# ── GET /api/ocean/data ────────────────────────────────────
@ocean_bp.route("/data", methods=["GET"])
@jwt_required()
def ocean_data():
    lat        = request.args.get("latitude",   type=float)
    lon        = request.args.get("longitude",  type=float)
    start_time = request.args.get("start_time", type=str)
    end_time   = request.args.get("end_time",   type=str)
    limit      = request.args.get("limit",      type=int, default=500)

    df = _read(FEATURES_FILE, OCEAN_COLS)
    df["time"] = pd.to_datetime(df["time"], errors="coerce")

    if lat is not None:
        df = df[df["latitude"] == lat]
    if lon is not None:
        df = df[df["longitude"] == lon]
    if start_time:
        df = df[df["time"] >= pd.to_datetime(start_time)]
    if end_time:
        df = df[df["time"] <= pd.to_datetime(end_time)]

    df = df.sort_values("time", ascending=False).head(limit)
    df["time"] = df["time"].astype(str)

    return jsonify({
        "success": True,
        "count":   len(df),
        "data":    df.where(df.notna(), other=None).to_dict(orient="records"),
    })


# ── GET /api/ocean/map ─────────────────────────────────────
@ocean_bp.route("/map", methods=["GET"])
@jwt_required()
def ocean_map():
    lat_min = request.args.get("lat_min", type=float)
    lat_max = request.args.get("lat_max", type=float)
    lon_min = request.args.get("lon_min", type=float)
    lon_max = request.args.get("lon_max", type=float)
    date    = request.args.get("date",    type=str)
    limit   = request.args.get("limit",   type=int, default=2000)

    df = _read(FEATURES_FILE, MAP_COLS)
    df["time"] = pd.to_datetime(df["time"], errors="coerce")

    if ANOMALY_FILE.exists():
        anom = pd.read_parquet(
            ANOMALY_FILE,
            columns=["time", "latitude", "longitude",
                     "validated_anomaly", "validated_anomaly_severity"]
        )
        anom["time"] = pd.to_datetime(anom["time"], errors="coerce")
        df = df.merge(anom, on=["time", "latitude", "longitude"], how="left")
        df["validated_anomaly"] = df["validated_anomaly"].fillna(0).astype(int)
        df["validated_anomaly_severity"] = df["validated_anomaly_severity"].fillna("NORMAL")
    else:
        df["validated_anomaly"]          = 0
        df["validated_anomaly_severity"] = "NORMAL"

    if date:
        df = df[df["time"].dt.date == pd.to_datetime(date).date()]
    if lat_min is not None:
        df = df[df["latitude"] >= lat_min]
    if lat_max is not None:
        df = df[df["latitude"] <= lat_max]
    if lon_min is not None:
        df = df[df["longitude"] >= lon_min]
    if lon_max is not None:
        df = df[df["longitude"] <= lon_max]

    df = df.head(limit)
    df["time"] = df["time"].astype(str)

    return jsonify({
        "success": True,
        "count":   len(df),
        "data":    df.where(df.notna(), other=None).to_dict(orient="records"),
    })
