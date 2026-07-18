from flask import (
    Blueprint,
    request
)

from flask_jwt_extended import (
    jwt_required
)

from services.product_service import (
    ProductService
)

import json
import os
import uuid

from werkzeug.utils import (
    secure_filename
)

product_bp = Blueprint(
    "product",
    __name__,
    url_prefix="/api/products"
)

UPLOAD_FOLDER = "uploads"

os.makedirs(
    UPLOAD_FOLDER,
    exist_ok=True
)

# =====================================
# GET ALL
# =====================================

@product_bp.route("", methods=["GET"])
def get_products():

    # =========================
    # PAGINATION
    # =========================

    page = request.args.get(
        "page",
        1,
        type=int
    )

    limit = request.args.get(
        "limit",
        10,
        type=int
    )

    # =========================
    # SEARCH
    # =========================

    keyword = request.args.get(
        "keyword",
        None,
        type=str
    )

    # =========================
    # FILTER CATEGORY
    # =========================

    category_id = request.args.get(
        "category_id",
        None,
        type=int
    )

    # =========================
    # FILTER BRAND
    # =========================

    brand_id = request.args.get(
        "brand_id",
        None,
        type=int
    )

    # =========================
    # FILTER PRICE
    # =========================

    min_price = request.args.get(
        "min_price",
        None,
        type=float
    )

    max_price = request.args.get(
        "max_price",
        None,
        type=float
    )

    # =========================
    # SORT
    # =========================

    sort = request.args.get(
        "sort",
        None,
        type=str
    )

    # =========================
    # FILTER STOCK STATUS
    # =========================

    stock_filter = request.args.get(
        "stock_filter",
        None,
        type=str
    )

    # =========================
    # HIDE OUT OF STOCK - THÊM MỚI
    # =========================
    
    hide_out_of_stock = request.args.get(
        "hide_out_of_stock",
        "true",  # Mặc định là true để ẩn sản phẩm hết hàng
        type=str
    )
    
    # Chuyển đổi sang boolean
    hide_out_of_stock = hide_out_of_stock.lower() in ('true', '1', 'yes', 'on')

    # =========================
    # CALL SERVICE
    # =========================

    return ProductService.get_all(

        page=page,

        limit=limit,

        keyword=keyword,

        category_id=category_id,

        brand_id=brand_id,

        min_price=min_price,

        max_price=max_price,

        sort=sort,

        stock_filter=stock_filter,
        
        hide_out_of_stock=hide_out_of_stock  # THÊM
    )


# =====================================
# GET DETAIL
# =====================================

@product_bp.route(
    "/<int:product_id>",
    methods=["GET"]
)
def get_product(product_id):

    return ProductService.get_by_id(
        product_id
    )


# =====================================
# CREATE
# =====================================

@product_bp.route(
    "",
    methods=["POST"]
)
@jwt_required()
def create_product():

    try:

        # =====================
        # BASIC INFO
        # =====================

        data = {

            "name":
                request.form.get("name"),

            "product_code":
                request.form.get(
                    "product_code"
                ),

            "category_id":
                request.form.get(
                    "category_id"
                ),

            "brand_id":
                request.form.get(
                    "brand_id"
                ),

            "description":
                request.form.get(
                    "description"
                )
        }

        # =====================
        # VARIANTS
        # =====================

        variants = request.form.get(
            "variants"
        )

        data["variants"] = (
            json.loads(variants)
            if variants else []
        )

        # =====================
        # IMAGES
        # =====================

        files = request.files.getlist(
            "images"
        )

        image_list = []

        for file in files:

            if file.filename == "":
                continue

            filename = (
                f"{uuid.uuid4()}_"
                f"{secure_filename(file.filename)}"
            )

            filepath = os.path.join(
                UPLOAD_FOLDER,
                filename
            )

            file.save(filepath)

            image_url = (
                f"http://127.0.0.1:5555/"
                f"uploads/{filename}"
            )

            image_list.append({
                "image_url": image_url
            })

        data["images"] = image_list

        return ProductService.create(
            data
        )

    except Exception as e:

        return {
            "success": False,
            "message": str(e)
        }, 500


# =====================================
# UPDATE
# =====================================

@product_bp.route(
    "/<int:product_id>",
    methods=["PUT"]
)
@jwt_required()
def update_product(product_id):

    try:

        # =====================
        # BASIC INFO
        # =====================

        data = {

            "name":
                request.form.get("name"),

            "product_code":
                request.form.get(
                    "product_code"
                ),

            "category_id":
                request.form.get(
                    "category_id"
                ),

            "brand_id":
                request.form.get(
                    "brand_id"
                ),

            "description":
                request.form.get(
                    "description"
                )
        }

        # =====================
        # VARIANTS
        # =====================

        variants = request.form.get(
            "variants"
        )

        data["variants"] = (
            json.loads(variants)
            if variants else []
        )

        # =====================
        # OLD IMAGES
        # =====================

        old_images = request.form.get(
            "old_images"
        )

        existing_images = (
            json.loads(old_images)
            if old_images else []
        )

        # =====================
        # NEW IMAGES
        # =====================

        files = request.files.getlist(
            "images"
        )

        image_list = []

        # keep old images

        image_list.extend(
            existing_images
        )

        # upload new images

        for file in files:

            if file.filename == "":
                continue

            filename = (

                f"{uuid.uuid4()}_"

                f"{secure_filename(file.filename)}"
            )

            filepath = os.path.join(
                UPLOAD_FOLDER,
                filename
            )

            file.save(filepath)

            image_url = (

                f"http://127.0.0.1:5555/"
                f"uploads/{filename}"
            )

            image_list.append({

                "image_url":
                    image_url
            })

        data["images"] = image_list

        return ProductService.update(
            product_id,
            data
        )

    except Exception as e:

        return {
            "success": False,
            "message": str(e)
        }, 500


# =====================================
# DELETE
# =====================================

@product_bp.route(
    "/<int:product_id>",
    methods=["DELETE"]
)
@jwt_required()
def delete_product(product_id):

    return ProductService.delete(
        product_id
    )


# =====================================
# SẢN PHẨM BÁN CHẠY
# =====================================

@product_bp.route("/best-selling", methods=["GET"])
def get_best_selling_products():
    limit = request.args.get('limit', 5, type=int)
    return ProductService.get_best_selling_products(limit=limit)


# =====================================
# STOCK SUMMARY - CẬP NHẬT
# =====================================

@product_bp.route("/stock-summary", methods=["GET"])
@jwt_required()
def get_stock_summary():
    """Lấy tổng quan số lượng sản phẩm với 4 loại cảnh báo"""
    return ProductService.get_stock_summary()