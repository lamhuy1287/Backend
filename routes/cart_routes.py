# routes/cart_routes.py

from flask import (
    Blueprint,
    request
)

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from services.cart_service import (
    CartService
)

cart_bp = Blueprint(
    "cart",
    __name__,
    url_prefix="/api/cart"
)

# =====================================
# GET CART
# =====================================

@cart_bp.route(
    "",
    methods=["GET"]
)
@jwt_required()
def get_cart():

    user_id = int(
        get_jwt_identity()
    )

    return CartService.get_cart(
        user_id
    )

# =====================================
# ADD ITEM
# =====================================

@cart_bp.route(
    "/items",
    methods=["POST"]
)
@jwt_required()
def add_item():

    user_id = int(
        get_jwt_identity()
    )

    data = request.json

    return CartService.add_item(
        user_id,
        data
    )

# =====================================
# UPDATE ITEM
# =====================================

@cart_bp.route(
    "/items/<int:item_id>",
    methods=["PUT"]
)
@jwt_required()
def update_item(item_id):

    user_id = int(
        get_jwt_identity()
    )

    data = request.json

    return CartService.update_item(
        user_id,
        item_id,
        data
    )

# =====================================
# DELETE ITEM
# =====================================

@cart_bp.route(
    "/items/<int:item_id>",
    methods=["DELETE"]
)
@jwt_required()
def remove_item(item_id):

    user_id = int(
        get_jwt_identity()
    )

    return CartService.remove_item(
        user_id,
        item_id
    )

# =====================================
# CLEAR CART
# =====================================

@cart_bp.route(
    "/clear",
    methods=["DELETE"]
)
@jwt_required()
def clear_cart():

    user_id = int(
        get_jwt_identity()
    )

    return CartService.clear_cart(
        user_id
    )