from extensions import db, bcrypt
from models import User
from flask_jwt_extended import create_access_token, get_jwt_identity


def register_user(data):

    full_name = data.get("full_name")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role")

    if not all([full_name, email, password, role]):
        return {
            "success": False,
            "message": "All fields are required"
        }, 400

    existing_user = User.query.filter_by(email=email).first()

    if existing_user:
        return {
            "success": False,
            "message": "Email already registered"
        }, 409

    hashed_password = bcrypt.generate_password_hash(password).decode("utf-8")

    user = User(
        full_name=full_name,
        email=email,
        password=hashed_password,
        role=role
    )

    db.session.add(user)
    db.session.commit()

    return {
        "success": True,
        "message": "Registration Successful"
    }, 201


def login_user(data):

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return {
            "success": False,
            "message": "Email and Password are required"
        }, 400

    user = User.query.filter_by(email=email).first()

    if not user:
        return {
            "success": False,
            "message": "Invalid Email or Password"
        }, 401

    if not bcrypt.check_password_hash(user.password, password):
        return {
            "success": False,
            "message": "Invalid Email or Password"
        }, 401

    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={
            "role": user.role,
            "email": user.email
        }
    )

    return {
        "success": True,
        "message": "Login Successful",
        "access_token": access_token,
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role
        }
    }, 200


def get_current_user_profile():

    try:

        user_id = int(get_jwt_identity())

        user = db.session.get(User, user_id)

        if user is None:
            return {
                "success": False,
                "message": "User not found"
            }, 404

        return {
            "success": True,
            "user": {
                "id": user.id,
                "full_name": user.full_name,
                "email": user.email,
                "role": user.role,
                "status": user.status,
                "created_at": user.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                "updated_at": user.updated_at.strftime("%Y-%m-%d %H:%M:%S")
            }
        }, 200

    except Exception as e:
        return {
            "success": False,
            "message": str(e)
        }, 500