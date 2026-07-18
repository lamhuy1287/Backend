# routes/payment_routes.py
from flask import Blueprint, request

from services.order_service import (
    OrderService
)

payment_bp = Blueprint(
    "payment",
    __name__,
    url_prefix="/api/payments"
)


@payment_bp.route(
    "/momo/return",
    methods=["GET", "POST"]
)
def momo_return():

    if request.is_json:
        data = request.get_json()
    else:
        data = request.values.to_dict()

    return OrderService.handle_momo_callback(
        data
    )


@payment_bp.route(
    "/momo-ipn",
    methods=["POST"]
)
def momo_ipn():

    if request.is_json:
        data = request.get_json()
    else:
        data = request.values.to_dict()

    return OrderService.handle_momo_callback(
        data
    )


@payment_bp.route(
    "/payos/webhook",
    methods=["POST"]
)
def payos_webhook():

    return OrderService.handle_payos_webhook(
        request.json
    )
