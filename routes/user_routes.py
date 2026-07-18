
from flask import Blueprint, request

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from services.user_service import UserService


user_bp = Blueprint(
    "user",
    __name__,
    url_prefix="/api/users"
)

# =====================================
# UPDATE PROFILE
# =====================================

@user_bp.route(
    "/profile",
    methods=["PUT"]
)
@jwt_required()
def update_profile():

    user_id = get_jwt_identity()

    data = request.json

    return UserService.update_profile(
        user_id,
        data
    )

