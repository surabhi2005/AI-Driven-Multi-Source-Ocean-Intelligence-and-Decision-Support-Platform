from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.risk.risk_engine import assess_risk, risk_summary


risk_bp = Blueprint("risk", __name__)


# ============================================================
# GET /api/risk/assess
# Returns per-observation risk scores with optional filters
# ============================================================

@risk_bp.route("/assess", methods=["GET"])
@jwt_required()
def assess():
    try:
        lat        = request.args.get("latitude",   type=float)
        lon        = request.args.get("longitude",  type=float)
        start_time = request.args.get("start_time", type=str)
        end_time   = request.args.get("end_time",   type=str)
        limit      = request.args.get("limit",      type=int, default=500)

        limit = min(max(limit, 1), 5000)

        results = assess_risk(
            lat=lat,
            lon=lon,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
        )

        return jsonify({
            "success": True,
            "count": len(results),
            "data": results,
        }), 200

    except Exception as e:
        print("RISK ASSESS ERROR:", str(e))
        return jsonify({
            "success": False,
            "message": "Failed to assess risk",
            "error": str(e),
        }), 500


# ============================================================
# GET /api/risk/summary
# Returns aggregated risk distribution and overall level
# ============================================================

@risk_bp.route("/summary", methods=["GET"])
@jwt_required()
def summary():
    try:
        limit = request.args.get("limit", type=int, default=2000)
        limit = min(max(limit, 1), 10000)

        result = risk_summary(limit=limit)

        return jsonify({"success": True, **result}), 200

    except Exception as e:
        print("RISK SUMMARY ERROR:", str(e))
        return jsonify({
            "success": False,
            "message": "Failed to load risk summary",
            "error": str(e),
        }), 500
