# routes/brand_routes.py
from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from services.brand_service import BrandService

brand_bp = Blueprint(
    "brand",
    __name__,
    url_prefix="/api/brands"
)


# =====================================
# GET ALL
# =====================================

@brand_bp.route("", methods=["GET"])
def get_brands():

    return BrandService.get_all()


# =====================================
# GET DETAIL
# =====================================

@brand_bp.route("/<int:brand_id>", methods=["GET"])
def get_brand(brand_id):

    return BrandService.get_by_id(brand_id)


# =====================================
# CREATE
# =====================================

@brand_bp.route("", methods=["POST"])
@jwt_required()
def create_brand():

    data = request.json or {}

    return BrandService.create(data)


# =====================================
# UPDATE
# =====================================

@brand_bp.route("/<int:brand_id>", methods=["PUT"])
@jwt_required()
def update_brand(brand_id):

    data = request.json or {}

    return BrandService.update(brand_id, data)


# =====================================
# DELETE
# =====================================

@brand_bp.route("/<int:brand_id>", methods=["DELETE"])
@jwt_required()
def delete_brand(brand_id):

    return BrandService.delete(brand_id)
