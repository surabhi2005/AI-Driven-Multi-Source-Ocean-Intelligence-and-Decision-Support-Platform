from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func
from models import ValidatedAnomaly

anomalies_bp = Blueprint("anomalies", __name__)


def _base_filters(query, args):
    severity   = args.get("severity",     type=str)
    atype      = args.get("anomaly_type", type=str)
    confidence = args.get("confidence",   type=str)
    date       = args.get("date",         type=str)
    lat_min    = args.get("lat_min",      type=float)
    lat_max    = args.get("lat_max",      type=float)
    lon_min    = args.get("lon_min",      type=float)
    lon_max    = args.get("lon_max",      type=float)

    if severity:
        query = query.filter(ValidatedAnomaly.validated_anomaly_severity == severity.upper())
    if atype:
        query = query.filter(ValidatedAnomaly.validated_anomaly_type.ilike(f"%{atype}%"))
    if confidence:
        query = query.filter(ValidatedAnomaly.validated_anomaly_confidence == confidence.upper())
    if date:
        from sqlalchemy import cast, Date
        query = query.filter(func.date(ValidatedAnomaly.time) == date)
    if lat_min is not None:
        query = query.filter(ValidatedAnomaly.latitude >= lat_min)
    if lat_max is not None:
        query = query.filter(ValidatedAnomaly.latitude <= lat_max)
    if lon_min is not None:
        query = query.filter(ValidatedAnomaly.longitude >= lon_min)
    if lon_max is not None:
        query = query.filter(ValidatedAnomaly.longitude <= lon_max)

    return query


# ── GET /api/anomalies ─────────────────────────────────────
@anomalies_bp.route("/", methods=["GET"])
@jwt_required()
def get_anomalies():
    limit      = request.args.get("limit",            type=int, default=500)
    only_valid = request.args.get("validated_only",   type=str, default="true")

    query = ValidatedAnomaly.query
    if only_valid.lower() != "false":
        query = query.filter(ValidatedAnomaly.validated_anomaly == 1)

    query = _base_filters(query, request.args)
    rows  = query.order_by(ValidatedAnomaly.time.desc()).limit(limit).all()

    return jsonify({
        "success": True,
        "count":   len(rows),
        "anomalies": [
            {
                "id":                           r.id,
                "time":                         r.time.isoformat() if r.time else None,
                "latitude":                     r.latitude,
                "longitude":                    r.longitude,
                "validated_anomaly":            r.validated_anomaly,
                "validated_anomaly_confidence": r.validated_anomaly_confidence,
                "validated_anomaly_severity":   r.validated_anomaly_severity,
                "validated_anomaly_type":       r.validated_anomaly_type,
                "validation_score":             r.validation_score,
                "model_agreement":              r.model_agreement,
                "data_quality_level":           r.data_quality_level,
            }
            for r in rows
        ],
    })


# ── GET /api/anomalies/summary ─────────────────────────────
@anomalies_bp.route("/summary", methods=["GET"])
@jwt_required()
def anomaly_summary():
    total = ValidatedAnomaly.query.count()
    validated = ValidatedAnomaly.query.filter(ValidatedAnomaly.validated_anomaly == 1).count()

    severity_counts = dict(
        ValidatedAnomaly.query
        .filter(ValidatedAnomaly.validated_anomaly == 1)
        .with_entities(
            ValidatedAnomaly.validated_anomaly_severity,
            func.count(ValidatedAnomaly.id)
        )
        .group_by(ValidatedAnomaly.validated_anomaly_severity)
        .all()
    )

    type_counts = dict(
        ValidatedAnomaly.query
        .filter(ValidatedAnomaly.validated_anomaly == 1)
        .with_entities(
            ValidatedAnomaly.validated_anomaly_type,
            func.count(ValidatedAnomaly.id)
        )
        .group_by(ValidatedAnomaly.validated_anomaly_type)
        .all()
    )

    confidence_counts = dict(
        ValidatedAnomaly.query
        .filter(ValidatedAnomaly.validated_anomaly == 1)
        .with_entities(
            ValidatedAnomaly.validated_anomaly_confidence,
            func.count(ValidatedAnomaly.id)
        )
        .group_by(ValidatedAnomaly.validated_anomaly_confidence)
        .all()
    )

    return jsonify({
        "success":              True,
        "total_observations":   total,
        "total_anomalies":      validated,
        "normal_count":         total - validated,
        "anomaly_percentage":   round(validated / total * 100, 2) if total else 0,
        "severity": {
            "medium":  severity_counts.get("MEDIUM",  0),
            "high":    severity_counts.get("HIGH",    0),
            "extreme": severity_counts.get("EXTREME", 0),
        },
        "anomaly_type_counts":      type_counts,
        "confidence_distribution":  confidence_counts,
    })


# ── GET /api/anomalies/isolation-forest ───────────────────
@anomalies_bp.route("/isolation-forest", methods=["GET"])
@jwt_required()
def isolation_forest():
    limit   = request.args.get("limit",    type=int, default=500)
    lat_min = request.args.get("lat_min",  type=float)
    lat_max = request.args.get("lat_max",  type=float)
    lon_min = request.args.get("lon_min",  type=float)
    lon_max = request.args.get("lon_max",  type=float)
    only_anomalies = request.args.get("anomalies_only", type=str, default="false")

    query = ValidatedAnomaly.query
    if only_anomalies.lower() == "true":
        query = query.filter(ValidatedAnomaly.isolation_forest_anomaly == 1)
    if lat_min is not None:
        query = query.filter(ValidatedAnomaly.latitude >= lat_min)
    if lat_max is not None:
        query = query.filter(ValidatedAnomaly.latitude <= lat_max)
    if lon_min is not None:
        query = query.filter(ValidatedAnomaly.longitude >= lon_min)
    if lon_max is not None:
        query = query.filter(ValidatedAnomaly.longitude <= lon_max)

    rows = query.order_by(ValidatedAnomaly.time.desc()).limit(limit).all()

    return jsonify({
        "success": True,
        "count":   len(rows),
        "data": [
            {
                "id":                          r.id,
                "time":                        r.time.isoformat() if r.time else None,
                "latitude":                    r.latitude,
                "longitude":                   r.longitude,
                "isolation_forest_score":      r.isolation_forest_score,
                "isolation_forest_anomaly":    r.isolation_forest_anomaly,
                "isolation_forest_strength":   r.isolation_forest_strength,
                "isolation_forest_severity":   r.isolation_forest_severity,
                "isolation_forest_type":       r.isolation_forest_type,
                "isolation_forest_confidence": r.isolation_forest_confidence,
            }
            for r in rows
        ],
    })


# ── GET /api/anomalies/dbscan ──────────────────────────────
@anomalies_bp.route("/dbscan", methods=["GET"])
@jwt_required()
def dbscan():
    limit   = request.args.get("limit",    type=int, default=500)
    lat_min = request.args.get("lat_min",  type=float)
    lat_max = request.args.get("lat_max",  type=float)
    lon_min = request.args.get("lon_min",  type=float)
    lon_max = request.args.get("lon_max",  type=float)
    only_anomalies = request.args.get("anomalies_only", type=str, default="false")

    query = ValidatedAnomaly.query
    if only_anomalies.lower() == "true":
        query = query.filter(ValidatedAnomaly.dbscan_anomaly == 1)
    if lat_min is not None:
        query = query.filter(ValidatedAnomaly.latitude >= lat_min)
    if lat_max is not None:
        query = query.filter(ValidatedAnomaly.latitude <= lat_max)
    if lon_min is not None:
        query = query.filter(ValidatedAnomaly.longitude >= lon_min)
    if lon_max is not None:
        query = query.filter(ValidatedAnomaly.longitude <= lon_max)

    rows = query.order_by(ValidatedAnomaly.time.desc()).limit(limit).all()

    return jsonify({
        "success": True,
        "count":   len(rows),
        "data": [
            {
                "id":                 r.id,
                "time":               r.time.isoformat() if r.time else None,
                "latitude":           r.latitude,
                "longitude":          r.longitude,
                "dbscan_cluster":     r.dbscan_cluster,
                "dbscan_anomaly":     r.dbscan_anomaly,
                "dbscan_distance":    r.dbscan_distance,
                "dbscan_severity":    r.dbscan_severity,
                "dbscan_anomaly_type":r.dbscan_anomaly_type,
            }
            for r in rows
        ],
    })
