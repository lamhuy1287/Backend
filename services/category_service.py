# services/category_service.py
from flask_jwt_extended import get_jwt_identity

from extensions import db

from models.category import Category
from models.user import User

from utils.response import (
    success,
    error
)


class CategoryService:

    @staticmethod
    def _is_admin():

        user_id = get_jwt_identity()

        if not user_id:
            return False

        user = User.query.get(int(user_id))

        return user is not None and user.role == "admin"

    @staticmethod
    def _build_tree(categories):

        category_map = {}

        for category in categories:
            category_map[category.id] = {
                "id": category.id,
                "name": category.name,
                "parent_id": category.parent_id,
                "children": []
            }

        tree = []

        for category in category_map.values():
            parent_id = category["parent_id"]
            if parent_id and parent_id in category_map:
                category_map[parent_id]["children"].append(category)
            else:
                tree.append(category)

        return tree

    # =====================================
    # GET ALL
    # =====================================

    @staticmethod
    def get_all():

        categories = Category.query.all()

        data = CategoryService._build_tree(categories)

        return success(
            "Category list",
            data
        )

    # =====================================
    # GET DETAIL
    # =====================================

    @staticmethod
    def get_by_id(category_id):

        category = Category.query.get(category_id)

        if not category:
            return error("Category not found", 404)

        return success(
            "Category detail",
            {
                "id": category.id,
                "name": category.name,
                "parent_id": category.parent_id
            }
        )

    # =====================================
    # CREATE
    # =====================================

    @staticmethod
    def create(data):

        if not CategoryService._is_admin():
            return error("Admin role required", 403)

        name = data.get("name")
        parent_id = data.get("parent_id")

        if not name:
            return error("Name is required")

        if parent_id is not None:
            parent = Category.query.get(parent_id)
            if not parent:
                return error("Parent category not found", 404)

        category = Category(
            name=name,
            parent_id=parent_id
        )

        db.session.add(category)
        db.session.commit()

        return success(
            "Create category success",
            {
                "id": category.id,
                "name": category.name,
                "parent_id": category.parent_id
            },
            status=201
        )

    # =====================================
    # UPDATE
    # =====================================

    @staticmethod
    def update(category_id, data):

        if not CategoryService._is_admin():
            return error("Admin role required", 403)

        category = Category.query.get(category_id)

        if not category:
            return error("Category not found", 404)

        name = data.get("name")
        parent_id = data.get("parent_id")

        if parent_id == category_id:
            return error("Category cannot be its own parent")

        if parent_id is not None:
            parent = Category.query.get(parent_id)
            if not parent:
                return error("Parent category not found", 404)

        if name:
            category.name = name

        category.parent_id = parent_id

        db.session.commit()

        return success(
            "Update category success",
            {
                "id": category.id,
                "name": category.name,
                "parent_id": category.parent_id
            }
        )

    # =====================================
    # DELETE
    # =====================================

    @staticmethod
    def delete(category_id):

        if not CategoryService._is_admin():
            return error("Admin role required", 403)

        category = Category.query.get(category_id)

        if not category:
            return error("Category not found", 404)

        db.session.delete(category)
        db.session.commit()

        return success(
            "Delete category success"
        )
