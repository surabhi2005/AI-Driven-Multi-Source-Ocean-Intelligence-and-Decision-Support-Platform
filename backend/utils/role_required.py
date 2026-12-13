from functools import wraps
from flask import jsonify
from flask_jwt_extended import (
    verify_jwt_in_request,
    get_jwt,
    get_jwt_identity,
)

from models import User


def role_required(*allowed_roles):
    def decorator(fn):

        @wraps(fn)
        def wrapper(*args, **kwargs):

            verify_jwt_in_request()

            claims = get_jwt()

            user_role = claims.get("role")

            # Tokens issued before role claims were added are still valid.
            # Resolve their role from the authenticated database user so
            # existing sessions can access protected authority endpoints.
            if not user_role:
                user = User.query.get(get_jwt_identity())
                user_role = user.role if user else None

            if user_role not in allowed_roles:
                return jsonify({
                    "success": False,
                    "message": "Access Denied"
                }), 403

            return fn(*args, **kwargs)

        return wrapper

    return decorator