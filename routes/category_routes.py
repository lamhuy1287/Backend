# routes/category_routes.py
from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from services.category_service import CategoryService

category_bp = Blueprint(
    "category",
    __name__,
    url_prefix="/api/categories"
)


# =====================================
# GET ALL
# =====================================

@category_bp.route("", methods=["GET"])
def get_categories():

    return CategoryService.get_all()


# =====================================
# GET DETAIL
# =====================================

@category_bp.route("/<int:category_id>", methods=["GET"])
def get_category(category_id):

    return CategoryService.get_by_id(category_id)


# =====================================
# CREATE
# =====================================

@category_bp.route("", methods=["POST"])
@jwt_required()
def create_category():

    data = request.json or {}

    return CategoryService.create(data)


# =====================================
# UPDATE
# =====================================

@category_bp.route("/<int:category_id>", methods=["PUT"])
@jwt_required()
def update_category(category_id):

    data = request.json or {}

    return CategoryService.update(category_id, data)


# =====================================
# DELETE
# =====================================

@category_bp.route("/<int:category_id>", methods=["DELETE"])
@jwt_required()
def delete_category(category_id):

    return CategoryService.delete(category_id)
