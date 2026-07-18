# routes/order_routes.py
from flask import (
    Blueprint,
    request
)

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from services.order_service import (
    OrderService
)

order_bp = Blueprint(
    "order",
    __name__,
    url_prefix="/api/orders"
)

# =====================================
# CHECKOUT
# =====================================

@order_bp.route(
    "/checkout",
    methods=["POST"]
)
@jwt_required()
def checkout():

    user_id = int(
        get_jwt_identity()
    )

    return OrderService.checkout(
        user_id,
        request.get_json()
    )


# =====================================
# GET MY ORDERS
# =====================================

@order_bp.route(
    "",
    methods=["GET"]
)
@jwt_required()
def get_my_orders():

    user_id = int(
        get_jwt_identity()
    )

    return OrderService.get_orders(
        user_id
    )


# =====================================
# GET ORDER DETAIL
# =====================================

@order_bp.route(
    "/<int:order_id>",
    methods=["GET"]
)
@jwt_required()
def get_order_detail(order_id):

    user_id = int(
        get_jwt_identity()
    )

    return OrderService.get_order_detail(
        user_id,
        order_id
    )


# =====================================
# USER - REQUEST RETURN
# =====================================

@order_bp.route(
    "/<int:order_id>/return",
    methods=["PUT"]
)
@jwt_required()
def request_return(order_id):

    user_id = int(
        get_jwt_identity()
    )

    return OrderService.request_return(
        user_id,
        order_id,
        request.get_json()
    )


# =====================================
# ADMIN - GET ALL ORDERS
# =====================================

@order_bp.route(
    "/admin/all",
    methods=["GET"]
)
@jwt_required()
def get_all_orders():

    return OrderService.get_all_orders()


# =====================================
# ADMIN - GET ORDER DETAIL
# =====================================

@order_bp.route(
    "/admin/<int:order_id>",
    methods=["GET"]
)
@jwt_required()
def get_admin_order_detail(order_id):

    return OrderService.get_admin_order_detail(
        order_id
    )


# =====================================
# ADMIN - UPDATE ORDER STATUS
# =====================================

@order_bp.route(
    "/admin/<int:order_id>/status",
    methods=["PUT"]
)
@jwt_required()
def update_order_status(order_id):

    return OrderService.update_order_status(
        order_id,
        request.get_json()
    )


# =====================================
# ADMIN - CANCEL ORDER
# =====================================

@order_bp.route(
    "/admin/<int:order_id>/cancel",
    methods=["PUT"]
)
@jwt_required()
def admin_cancel_order(order_id):

    return OrderService.admin_cancel_order(
        order_id,
        request.get_json()
    )


# =====================================
# ADMIN - UPDATE PAYMENT STATUS
# =====================================

@order_bp.route(
    "/admin/<int:order_id>/payment-status",
    methods=["PUT"]
)
@jwt_required()
def update_payment_status(order_id):

    return OrderService.update_payment_status(
        order_id,
        request.get_json()
    )


# =====================================
# ADMIN - DELETE ORDER
# =====================================

@order_bp.route(
    "/admin/<int:order_id>",
    methods=["DELETE"]
)
@jwt_required()
def delete_order(order_id):

    return OrderService.delete_order(
        order_id
    )

@order_bp.route(
    "/<int:order_id>/cancel",
    methods=["PUT"]
)
@jwt_required()
def cancel_order(order_id):

    user_id = int(
        get_jwt_identity()
    )

    return OrderService.cancel_order(
        user_id,
        order_id
    )


@order_bp.route(
    "/vnpay-return",
    methods=["GET"]
)
def vnpay_return():

    return OrderService.handle_vnpay_callback(
        request.args
    )