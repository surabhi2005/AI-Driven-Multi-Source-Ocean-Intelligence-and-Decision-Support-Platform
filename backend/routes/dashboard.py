from flask import Blueprint
from flask_jwt_extended import jwt_required
from utils.role_required import role_required

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/researcher", methods=["GET"])
@jwt_required()
@role_required("Researcher")
def researcher_dashboard():
    return {
        "success": True,
        "message": "Welcome Researcher Dashboard"
    }


@dashboard_bp.route("/marine-user", methods=["GET"])
@jwt_required()
@role_required("Marine User")
def marine_user_dashboard():
    return {
        "success": True,
        "message": "Welcome Marine User Dashboard"
    }


@dashboard_bp.route("/authority", methods=["GET"])
@jwt_required()
@role_required("Marine Authority")
def authority_dashboard():
    return {
        "success": True,
        "message": "Welcome Marine Authority Dashboard"
    }


@dashboard_bp.route("/admin", methods=["GET"])
@jwt_required()
@role_required("Admin")
def admin_dashboard():
    return {
        "success": True,
        "message": "Welcome Admin Dashboard"
    }