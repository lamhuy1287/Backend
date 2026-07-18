# services/brand_service.py
from flask_jwt_extended import get_jwt_identity

from extensions import db

from models.category import Brand
from models.user import User

from utils.response import (
    success,
    error
)


class BrandService:

    @staticmethod
    def _is_admin():

        user_id = get_jwt_identity()

        if not user_id:
            return False

        user = User.query.get(user_id)

        return user is not None and user.role == "admin"

    # =====================================
    # GET ALL
    # =====================================

    @staticmethod
    def get_all():

        brands = Brand.query.all()

        data = [
            {
                "id": brand.id,
                "name": brand.name
            }
            for brand in brands
        ]

        return success(
            "Brand list",
            data
        )

    # =====================================
    # GET DETAIL
    # =====================================

    @staticmethod
    def get_by_id(brand_id):

        brand = Brand.query.get(brand_id)

        if not brand:
            return error("Brand not found", 404)

        return success(
            "Brand detail",
            {
                "id": brand.id,
                "name": brand.name
            }
        )

    # =====================================
    # CREATE
    # =====================================

    @staticmethod
    def create(data):

        if not BrandService._is_admin():
            return error("Admin role required", 403)

        name = data.get("name")

        if not name:
            return error("Name is required")

        brand = Brand(
            name=name
        )

        db.session.add(brand)
        db.session.commit()

        return success(
            "Create brand success",
            {
                "id": brand.id,
                "name": brand.name
            },
            status=201
        )

    # =====================================
    # UPDATE
    # =====================================

    @staticmethod
    def update(brand_id, data):

        if not BrandService._is_admin():
            return error("Admin role required", 403)

        brand = Brand.query.get(brand_id)

        if not brand:
            return error("Brand not found", 404)

        name = data.get("name")

        if name:
            brand.name = name

        db.session.commit()

        return success(
            "Update brand success",
            {
                "id": brand.id,
                "name": brand.name
            }
        )

    # =====================================
    # DELETE
    # =====================================

    @staticmethod
    def delete(brand_id):

        if not BrandService._is_admin():
            return error("Admin role required", 403)

        brand = Brand.query.get(brand_id)

        if not brand:
            return error("Brand not found", 404)

        db.session.delete(brand)
        db.session.commit()

        return success(
            "Delete brand success"
        )
