from flask import request, jsonify

from services.auth_service import (
    register_user,
    login_user,
    get_current_user_profile
)


def register():

    data = request.get_json()

    response, status = register_user(data)

    return jsonify(response), status


def login():

    data = request.get_json()

    response, status = login_user(data)

    return jsonify(response), status


def get_profile():

    response, status = get_current_user_profile()

    return jsonify(response), status