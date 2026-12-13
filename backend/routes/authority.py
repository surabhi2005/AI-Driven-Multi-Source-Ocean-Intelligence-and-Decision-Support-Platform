from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from datetime import datetime

from extensions import db
from models.marine_alert import MarineAlert
from models.marine_zone import MarineZone
from utils.role_required import role_required

authority_bp = Blueprint("authority", __name__)


# ============================================================
# PUBLIC ALERT FEED — GET /api/authority/active-alerts
# Authenticated users can read active authority alerts.
# ============================================================

@authority_bp.route("/active-alerts", methods=["GET"])
@jwt_required()
def get_active_alerts():
    try:
        limit = request.args.get("limit", type=int, default=20)
        limit = min(max(limit, 1), 100)

        alerts = (
            MarineAlert.query
            .filter(MarineAlert.status == "ACTIVE")
            .order_by(MarineAlert.created_at.desc())
            .limit(limit)
            .all()
        )

        return jsonify({
            "success": True,
            "count": len(alerts),
            "alerts": [alert.to_dict() for alert in alerts],
        }), 200

    except Exception as e:
        return jsonify({
            "success": False,
            "message": "Failed to load active alerts",
        }), 500


# ============================================================
# ALERTS — GET /api/authority/alerts
# ============================================================

@authority_bp.route("/alerts", methods=["GET"])
@jwt_required()
@role_required("marine_authority")
def get_alerts():
    try:
        status   = request.args.get("status",   type=str)
        severity = request.args.get("severity", type=str)
        limit    = min(request.args.get("limit", type=int, default=100), 500)

        query = MarineAlert.query

        if status:
            query = query.filter(MarineAlert.status == status.upper())
        if severity:
            query = query.filter(MarineAlert.severity == severity.upper())

        alerts = (
            query
            .order_by(MarineAlert.created_at.desc())
            .limit(limit)
            .all()
        )

        return jsonify({
            "success": True,
            "count":   len(alerts),
            "alerts":  [a.to_dict() for a in alerts],
        }), 200

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ============================================================
# ALERTS — POST /api/authority/alerts
# ============================================================

@authority_bp.route("/alerts", methods=["POST"])
@jwt_required()
@role_required("marine_authority")
def create_alert():
    try:
        data     = request.get_json() or {}
        claims   = get_jwt()
        username = claims.get("sub", "authority")

        title    = (data.get("title") or "").strip()
        severity = (data.get("severity") or "MEDIUM").upper()
        desc     = (data.get("description") or "").strip()
        lat      = data.get("latitude")
        lon      = data.get("longitude")
        score    = data.get("risk_score")

        if not title:
            return jsonify({"success": False, "message": "Title is required"}), 400

        if severity not in ("LOW", "MEDIUM", "HIGH", "EXTREME"):
            return jsonify({"success": False, "message": "Invalid severity"}), 400

        alert = MarineAlert(
            title=title,
            severity=severity,
            status="ACTIVE",
            latitude=float(lat)   if lat   is not None else None,
            longitude=float(lon)  if lon   is not None else None,
            description=desc      if desc  else None,
            risk_score=float(score) if score is not None else None,
            created_by=username,
        )

        db.session.add(alert)
        db.session.commit()

        return jsonify({"success": True, "alert": alert.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


# ============================================================
# ALERTS — PATCH /api/authority/alerts/<id>/resolve
# ============================================================

@authority_bp.route("/alerts/<int:alert_id>/resolve", methods=["PATCH"])
@jwt_required()
@role_required("marine_authority")
def resolve_alert(alert_id):
    try:
        alert = MarineAlert.query.get(alert_id)

        if not alert:
            return jsonify({"success": False, "message": "Alert not found"}), 404

        alert.status      = "RESOLVED"
        alert.resolved_at = datetime.utcnow()
        db.session.commit()

        return jsonify({"success": True, "alert": alert.to_dict()}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


# ============================================================
# ZONES — GET /api/authority/zones
# ============================================================

@authority_bp.route("/zones", methods=["GET"])
@jwt_required()
@role_required("marine_authority")
def get_zones():
    try:
        limit = min(request.args.get("limit", type=int, default=100), 500)

        zones = (
            MarineZone.query
            .order_by(MarineZone.created_at.desc())
            .limit(limit)
            .all()
        )

        return jsonify({
            "success": True,
            "count":   len(zones),
            "zones":   [z.to_dict() for z in zones],
        }), 200

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ============================================================
# ZONES — POST /api/authority/zones
# ============================================================

@authority_bp.route("/zones", methods=["POST"])
@jwt_required()
@role_required("marine_authority")
def create_zone():
    try:
        data     = request.get_json() or {}
        claims   = get_jwt()
        username = claims.get("sub", "authority")

        name      = (data.get("name") or "").strip()
        zone_type = (data.get("zone_type") or "GENERAL").upper()
        status    = (data.get("status") or "OPEN").upper()
        desc      = (data.get("description") or "").strip()

        for field in ("lat_min", "lat_max", "lon_min", "lon_max"):
            if data.get(field) is None:
                return jsonify({"success": False, "message": f"{field} is required"}), 400

        if not name:
            return jsonify({"success": False, "message": "Zone name is required"}), 400

        if zone_type not in ("FISHING", "SHIPPING", "RESTRICTED", "GENERAL"):
            return jsonify({"success": False, "message": "Invalid zone_type"}), 400

        if status not in ("OPEN", "CAUTION", "RESTRICTED", "CLOSED"):
            return jsonify({"success": False, "message": "Invalid status"}), 400

        zone = MarineZone(
            name=name,
            zone_type=zone_type,
            status=status,
            lat_min=float(data["lat_min"]),
            lat_max=float(data["lat_max"]),
            lon_min=float(data["lon_min"]),
            lon_max=float(data["lon_max"]),
            description=desc if desc else None,
            created_by=username,
        )

        db.session.add(zone)
        db.session.commit()

        return jsonify({"success": True, "zone": zone.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


# ============================================================
# ZONES — PATCH /api/authority/zones/<id>/status
# ============================================================

@authority_bp.route("/zones/<int:zone_id>/status", methods=["PATCH"])
@jwt_required()
@role_required("marine_authority")
def update_zone_status(zone_id):
    try:
        data   = request.get_json() or {}
        status = (data.get("status") or "").upper()

        if status not in ("OPEN", "CAUTION", "RESTRICTED", "CLOSED"):
            return jsonify({"success": False, "message": "Invalid status"}), 400

        zone = MarineZone.query.get(zone_id)

        if not zone:
            return jsonify({"success": False, "message": "Zone not found"}), 404

        zone.status     = status
        zone.updated_at = datetime.utcnow()
        db.session.commit()

        return jsonify({"success": True, "zone": zone.to_dict()}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
