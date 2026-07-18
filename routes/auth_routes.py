# routes/auth_routes.py

from flask import Blueprint, request

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from services.auth_service import AuthService

from utils.response import success


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/api/auth"
)

# =====================================
# REGISTER
# =====================================

@auth_bp.route(
    "/register",
    methods=["POST"]
)
def register():

    data = request.json

    return AuthService.register(data)


# =====================================
# LOGIN
# =====================================

@auth_bp.route(
    "/login",
    methods=["POST"]
)
def login():

    data = request.json

    return AuthService.login(data)


# =====================================
# LOGOUT
# =====================================

@auth_bp.route(
    "/logout",
    methods=["POST"]
)
def logout():

    return AuthService.logout()


# =====================================
# CURRENT USER
# =====================================

@auth_bp.route(
    "/me",
    methods=["GET"]
)
@jwt_required()
def me():

    user_id = get_jwt_identity()

    return success(
        "Current user",
        {
            "user_id": user_id
        }
    )