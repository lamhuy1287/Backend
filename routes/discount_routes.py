# routes/discount_routes.py
from flask import (
    Blueprint,
    request
)

from flask_jwt_extended import jwt_required

from services.discount_service import DiscountService

discount_bp = Blueprint(
    "discount",
    __name__,
    url_prefix="/api/admin"
)


# =====================================
# GET VARIANT OPTIONS (for dropdown)
# =====================================

@discount_bp.route(
    "/product-variants",
    methods=["GET"]
)
@jwt_required()
def get_variant_options():
    """
    GET /api/admin/product-variants
    
    Lấy danh sách variant cho dropdown tạo discount.
    """
    return DiscountService.get_variant_options()


# =====================================
# GET ALL DISCOUNTS
# =====================================

@discount_bp.route(
    "/discounts",
    methods=["GET"]
)
@jwt_required()
def get_discounts():
    """
    GET /api/admin/discounts
    """
    return DiscountService.get_all(
        page=int(request.args.get("page", 1)),
        limit=int(request.args.get("limit", 10))
    )


# =====================================
# GET DISCOUNT DETAIL
# =====================================

@discount_bp.route(
    "/discounts/<int:discount_id>",
    methods=["GET"]
)
@jwt_required()
def get_discount(discount_id):
    """
    GET /api/admin/discounts/<id>
    """
    return DiscountService.get_by_id(discount_id)


# =====================================
# CREATE DISCOUNT (CẬP NHẬT - HỖ TRỢ NHIỀU CẤP ĐỘ)
# =====================================

@discount_bp.route(
    "/discounts",
    methods=["POST"]
)
@jwt_required()
def create_discount():
    """
    POST /api/admin/discounts
    
    Body mới hỗ trợ:
    {
        "discount_level": "variant" | "product" | "category",
        "discount_type": "percent" | "fixed",
        "discount_value": 10,
        "priority": 0,
        "start_at": "2024-01-01T00:00:00",
        "end_at": "2024-12-31T23:59:59",
        "is_active": true,
        
        // CHO variant level
        "product_variant_id": 123,
        
        // CHO product level
        "product_id": 456,
        "apply_to_all_variants": true,
        
        // CHO category level
        "category_id": 789,
        "apply_to_all_products": true
    }
    """
    return DiscountService.create(
        request.get_json()
    )


# =====================================
# UPDATE DISCOUNT
# =====================================

@discount_bp.route(
    "/discounts/<int:discount_id>",
    methods=["PUT"]
)
@jwt_required()
def update_discount(discount_id):
    """
    PUT /api/admin/discounts/<id>
    """
    return DiscountService.update(
        discount_id,
        request.get_json()
    )


# =====================================
# DELETE DISCOUNT
# =====================================

@discount_bp.route(
    "/discounts/<int:discount_id>",
    methods=["DELETE"]
)
@jwt_required()
def delete_discount(discount_id):
    """
    DELETE /api/admin/discounts/<id>
    """
    return DiscountService.delete(discount_id)


# =====================================
# TOGGLE DISCOUNT ACTIVE STATUS
# =====================================

@discount_bp.route(
    "/discounts/<int:discount_id>/toggle",
    methods=["PATCH"]
)
@jwt_required()
def toggle_discount(discount_id):
    """
    PATCH /api/admin/discounts/<id>/toggle
    
    Bật/tắt nhanh trạng thái discount.
    """
    return DiscountService.toggle_active(discount_id)


# =====================================
# GET PARENT CATEGORIES
# =====================================

@discount_bp.route(
    "/categories/parents",
    methods=["GET"]
)
@jwt_required()
def get_parent_categories():
    """
    GET /api/admin/categories/parents
    """
    return DiscountService.get_parent_categories()


# =====================================
# GET CHILD CATEGORIES
# =====================================

@discount_bp.route(
    "/categories/<int:parent_id>/children",
    methods=["GET"]
)
@jwt_required()
def get_child_categories(parent_id):
    """
    GET /api/admin/categories/<parent_id>/children
    """
    return DiscountService.get_child_categories(
        parent_id
    )


# =====================================
# GET PRODUCTS BY CATEGORY
# =====================================

@discount_bp.route(
    "/categories/<int:category_id>/products",
    methods=["GET"]
)
@jwt_required()
def get_products_by_category(category_id):
    """
    GET /api/admin/categories/<category_id>/products
    """
    return DiscountService.get_products_by_category(
        category_id
    )


# =====================================
# GET VARIANTS BY PRODUCT
# =====================================

@discount_bp.route(
    "/products/<int:product_id>/variants",
    methods=["GET"]
)
@jwt_required()
def get_variants_by_product(product_id):
    """
    GET /api/admin/products/<product_id>/variants
    """
    return DiscountService.get_variants_by_product(
        product_id
    )


# ========================= ✅ THÊM MỚI =========================

# =====================================
# CREATE DISCOUNT FOR PRODUCT (ALL VARIANTS)
# =====================================

@discount_bp.route(
    "/discounts/products",
    methods=["POST"]
)
@jwt_required()
def create_product_discount():
    """
    POST /api/admin/discounts/products
    
    Tạo discount cho TẤT CẢ biến thể của một sản phẩm
    
    Body:
    {
        "product_id": 456,
        "discount_type": "percent",
        "discount_value": 10,
        "priority": 0,
        "start_at": "2024-01-01T00:00:00",
        "end_at": "2024-12-31T23:59:59",
        "is_active": true
    }
    """
    return DiscountService.create_for_product(
        request.get_json()
    )


# =====================================
# CREATE DISCOUNT FOR CATEGORY (ALL PRODUCTS IN CATEGORY)
# =====================================

@discount_bp.route(
    "/discounts/categories",
    methods=["POST"]
)
@jwt_required()
def create_category_discount():
    """
    POST /api/admin/discounts/categories
    
    Tạo discount cho TẤT CẢ sản phẩm trong danh mục
    
    Body:
    {
        "category_id": 789,
        "discount_type": "percent",
        "discount_value": 15,
        "priority": 0,
        "start_at": "2024-01-01T00:00:00",
        "end_at": "2024-12-31T23:59:59",
        "is_active": true
    }
    """
    return DiscountService.create_for_category(
        request.get_json()
    )


# =====================================
# GET DISCOUNTS BY PRODUCT
# =====================================

@discount_bp.route(
    "/products/<int:product_id>/discounts",
    methods=["GET"]
)
@jwt_required()
def get_discounts_by_product(product_id):
    """
    GET /api/admin/products/<product_id>/discounts
    
    Lấy tất cả discounts của sản phẩm (áp dụng cho các variants)
    """
    return DiscountService.get_by_product(product_id)


# =====================================
# GET DISCOUNTS BY CATEGORY
# =====================================

@discount_bp.route(
    "/categories/<int:category_id>/discounts",
    methods=["GET"]
)
@jwt_required()
def get_discounts_by_category(category_id):
    """
    GET /api/admin/categories/<category_id>/discounts
    
    Lấy tất cả discounts của danh mục
    """
    return DiscountService.get_by_category(category_id)