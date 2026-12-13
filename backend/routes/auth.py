from flask import Blueprint, request, jsonify

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity,
    create_access_token
)

from extensions import bcrypt, db
from models import User
from services.auth_service import register_user


# ============================================================
# AUTH BLUEPRINT
# ============================================================

auth_bp = Blueprint("auth", __name__)


# ============================================================
# HELPER
# ============================================================

def get_current_user():

    user_id = get_jwt_identity()

    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        pass

    return User.query.get(user_id)


# ============================================================
# REGISTER
# POST /api/auth/register
# ============================================================

@auth_bp.route("/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    try:
        response, status = register_user(data)
        return jsonify(response), status
    except Exception as e:
        db.session.rollback()
        print("Registration error:", str(e))
        return jsonify({
            "success": False,
            "message": "Registration failed"
        }), 500


# ============================================================
# LOGIN
# POST /api/auth/login
# ============================================================

@auth_bp.route("/login", methods=["POST"])
def login():

    try:

        data = request.get_json(silent=True) or {}

        email = (
            data.get("email") or ""
        ).strip().lower()

        password = (
            data.get("password") or ""
        )

        # ----------------------------------------------------
        # VALIDATION
        # ----------------------------------------------------

        if not email:

            return jsonify({
                "success": False,
                "message": "Email is required"
            }), 400

        if not password:

            return jsonify({
                "success": False,
                "message": "Password is required"
            }), 400


        # ----------------------------------------------------
        # FIND USER
        # ----------------------------------------------------

        user = User.query.filter_by(
            email=email
        ).first()


        if not user:

            return jsonify({
                "success": False,
                "message": "Invalid email or password"
            }), 401


        # ----------------------------------------------------
        # CHECK PASSWORD
        # IMPORTANT:
        # User model uses `password`
        # ----------------------------------------------------

        try:

            password_valid = (
                bcrypt.check_password_hash(
                    user.password,
                    password
                )
            )

        except Exception as password_error:

            print(
                "Login password verification error:",
                str(password_error)
            )

            return jsonify({
                "success": False,
                "message": "Unable to verify password"
            }), 500


        if not password_valid:

            return jsonify({
                "success": False,
                "message": "Invalid email or password"
            }), 401


        # ----------------------------------------------------
        # CREATE JWT
        # ----------------------------------------------------

        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={
                "role": user.role,
                "email": user.email,
            }
        )


        # ----------------------------------------------------
        # RESPONSE
        # ----------------------------------------------------

        return jsonify({

            "success": True,

            "message": "Login successful",

            "access_token": access_token,

            "user": {

                "id": user.id,

                "full_name":
                    user.full_name,

                "email":
                    user.email,

                "role":
                    user.role

            }

        }), 200


    except Exception as e:

        print(
            "Login error:",
            str(e)
        )

        return jsonify({

            "success": False,

            "message": "Login failed"

        }), 500


# ============================================================
# GET PROFILE
# GET /api/auth/profile
# ============================================================

@auth_bp.route("/profile", methods=["GET"])
@jwt_required()
def get_profile():

    try:

        user = get_current_user()


        if not user:

            return jsonify({

                "success": False,

                "message":
                    "User not found"

            }), 404


        return jsonify({

            "success": True,

            "user": {

                "id":
                    user.id,

                "full_name":
                    user.full_name,

                "email":
                    user.email,

                "role":
                    user.role,

                "created_at":
                    user.created_at.isoformat()
                    if getattr(
                        user,
                        "created_at",
                        None
                    )
                    else None

            }

        }), 200


    except Exception as e:

        print(
            "Profile error:",
            str(e)
        )

        return jsonify({

            "success": False,

            "message":
                "Failed to load profile"

        }), 500


# ============================================================
# UPDATE PROFILE
# PUT /api/auth/profile
# ============================================================

@auth_bp.route("/profile", methods=["PUT"])
@jwt_required()
def update_profile():

    try:

        user = get_current_user()


        if not user:

            return jsonify({

                "success": False,

                "message":
                    "User not found"

            }), 404


        data = request.get_json(
            silent=True
        ) or {}


        full_name = (
            data.get("full_name") or ""
        ).strip()


        email = (
            data.get("email") or ""
        ).strip().lower()


        # ----------------------------------------------------
        # VALIDATE NAME
        # ----------------------------------------------------

        if not full_name:

            return jsonify({

                "success": False,

                "message":
                    "Full name is required"

            }), 400


        if len(full_name) < 2:

            return jsonify({

                "success": False,

                "message":
                    "Full name must contain at least 2 characters"

            }), 400


        # ----------------------------------------------------
        # VALIDATE EMAIL
        # ----------------------------------------------------

        if not email:

            return jsonify({

                "success": False,

                "message":
                    "Email address is required"

            }), 400


        if (
            "@" not in email
            or "." not in email
        ):

            return jsonify({

                "success": False,

                "message":
                    "Please enter a valid email address"

            }), 400


        # ----------------------------------------------------
        # DUPLICATE EMAIL
        # ----------------------------------------------------

        existing_user = User.query.filter(
            User.email == email,
            User.id != user.id
        ).first()


        if existing_user:

            return jsonify({

                "success": False,

                "message":
                    "Email address is already in use"

            }), 409


        # ----------------------------------------------------
        # UPDATE
        # ----------------------------------------------------

        user.full_name = full_name

        user.email = email


        db.session.commit()


        return jsonify({

            "success": True,

            "message":
                "Profile updated successfully",

            "user": {

                "id":
                    user.id,

                "full_name":
                    user.full_name,

                "email":
                    user.email,

                "role":
                    user.role,

                "created_at":
                    user.created_at.isoformat()
                    if getattr(
                        user,
                        "created_at",
                        None
                    )
                    else None

            }

        }), 200


    except Exception as e:

        print(
            "Update profile error:",
            str(e)
        )


        db.session.rollback()


        return jsonify({

            "success": False,

            "message":
                "Failed to update profile"

        }), 500


# ============================================================
# CHANGE PASSWORD
# POST /api/auth/change-password
# ============================================================

@auth_bp.route(
    "/change-password",
    methods=["POST"]
)
@jwt_required()
def change_password():

    try:

        # ----------------------------------------------------
        # GET USER
        # ----------------------------------------------------

        user = get_current_user()


        if not user:

            return jsonify({

                "success": False,

                "message":
                    "User not found"

            }), 404


        # ----------------------------------------------------
        # REQUEST DATA
        # ----------------------------------------------------

        data = request.get_json(
            silent=True
        ) or {}


        print(
            "Change password request fields:",
            list(data.keys())
        )


        current_password = (
            data.get("current_password") or ""
        )


        new_password = (
            data.get("new_password") or ""
        )


        confirm_password = (
            data.get("confirm_password") or ""
        )


        # ----------------------------------------------------
        # VALIDATION
        # ----------------------------------------------------

        if not current_password:

            return jsonify({

                "success": False,

                "message":
                    "Current password is required"

            }), 400


        if not new_password:

            return jsonify({

                "success": False,

                "message":
                    "New password is required"

            }), 400


        if not confirm_password:

            return jsonify({

                "success": False,

                "message":
                    "Confirm password is required"

            }), 400


        if len(new_password) < 8:

            return jsonify({

                "success": False,

                "message":
                    "New password must contain at least 8 characters"

            }), 400


        if new_password != confirm_password:

            return jsonify({

                "success": False,

                "message":
                    "New password and confirm password do not match"

            }), 400


        # ----------------------------------------------------
        # CHECK CURRENT PASSWORD
        # ----------------------------------------------------

        try:

            current_password_valid = (
                bcrypt.check_password_hash(
                    user.password,
                    current_password
                )
            )

        except Exception as password_error:

            print(
                "Current password verification error:",
                str(password_error)
            )

            return jsonify({

                "success": False,

                "message":
                    "Unable to verify current password"

            }), 500


        if not current_password_valid:

            return jsonify({

                "success": False,

                "message":
                    "Current password is incorrect"

            }), 401


        # ----------------------------------------------------
        # CHECK SAME PASSWORD
        # ----------------------------------------------------

        try:

            same_password = (
                bcrypt.check_password_hash(
                    user.password,
                    new_password
                )
            )

        except Exception as password_error:

            print(
                "New password comparison error:",
                str(password_error)
            )

            return jsonify({

                "success": False,

                "message":
                    "Unable to validate new password"

            }), 500


        if same_password:

            return jsonify({

                "success": False,

                "message":
                    "New password must be different from current password"

            }), 400


        # ----------------------------------------------------
        # GENERATE NEW PASSWORD
        # ----------------------------------------------------

        new_password_hash = (
            bcrypt.generate_password_hash(
                new_password
            )
        )


        # Flask-Bcrypt normally returns bytes.
        # Convert to string before storing.

        if isinstance(
            new_password_hash,
            bytes
        ):

            new_password_hash = (
                new_password_hash.decode("utf-8")
            )


        # ----------------------------------------------------
        # SAVE
        # ----------------------------------------------------

        user.password = new_password_hash


        db.session.commit()


        print(
            "Password changed successfully for user:",
            user.id
        )


        # ----------------------------------------------------
        # RESPONSE
        # ----------------------------------------------------

        return jsonify({

            "success": True,

            "message":
                "Password changed successfully"

        }), 200


    except Exception as e:

        print(
            "Change password error:",
            str(e)
        )


        try:

            db.session.rollback()

        except Exception:

            pass


        return jsonify({

            "success": False,

            "message":
                "Failed to change password"

        }), 500