from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from models import OceanPrediction

predictions_bp = Blueprint("predictions", __name__)


@predictions_bp.route("/", methods=["GET"])
@jwt_required()
def get_predictions():
    horizon  = request.args.get("horizon",  type=int)
    source   = request.args.get("source",   type=str)
    lat_min  = request.args.get("lat_min",  type=float)
    lat_max  = request.args.get("lat_max",  type=float)
    lon_min  = request.args.get("lon_min",  type=float)
    lon_max  = request.args.get("lon_max",  type=float)
    limit    = request.args.get("limit",    type=int, default=500)

    query = OceanPrediction.query

    if horizon:
        query = query.filter(OceanPrediction.prediction_horizon == horizon)
    if source:
        query = query.filter(OceanPrediction.source == source)
    if lat_min is not None:
        query = query.filter(OceanPrediction.latitude >= lat_min)
    if lat_max is not None:
        query = query.filter(OceanPrediction.latitude <= lat_max)
    if lon_min is not None:
        query = query.filter(OceanPrediction.longitude >= lon_min)
    if lon_max is not None:
        query = query.filter(OceanPrediction.longitude <= lon_max)

    rows = query.order_by(OceanPrediction.time.desc()).limit(limit).all()

    return jsonify({
        "success": True,
        "count": len(rows),
        "predictions": [
            {
                "id":                 r.id,
                "origin_time":        r.origin_time.isoformat() if r.origin_time else None,
                "time":               r.time.isoformat() if r.time else None,
                "latitude":           r.latitude,
                "longitude":          r.longitude,
                "sst_current":        r.sst_current,
                "sst_actual":         r.sst_actual,
                "sst_predicted":      r.sst_predicted,
                "prediction_horizon": r.prediction_horizon,
                "prediction_error":   r.prediction_error,
                "model_name":         r.model_name,
                "confidence":         r.confidence,
                "source":             r.source,
            }
            for r in rows
        ],
    })
