
# routes/__init__.py

from flask import Blueprint, jsonify

from .auth_routes import auth_bp
from .category_routes import category_bp
from .brand_routes import brand_bp
from .product_routes import product_bp
from .cart_routes import cart_bp
from .order_routes import order_bp
from .payment_routes import payment_bp
from .coupon_routes import coupon_bp
from .admin_routes import admin_bp
from .discount_routes import discount_bp
from .chat_routes import chat_bp 

# =========================
# NEW
# =========================

from .user_routes import user_bp


main_bp = Blueprint(
    "main",
    __name__
)


@main_bp.route("/")
def home():

    return jsonify({
        "message": "Hello, World!"
    })


def register_routes(app):

    # MAIN
    app.register_blueprint(main_bp)

    # AUTH
    app.register_blueprint(auth_bp)

    # CATEGORY
    app.register_blueprint(category_bp)

    # BRAND
    app.register_blueprint(brand_bp)

    # PRODUCT
    app.register_blueprint(product_bp)

    # CART
    app.register_blueprint(cart_bp)

    # ORDER
    app.register_blueprint(order_bp)

    # PAYMENTS
    app.register_blueprint(payment_bp)

    # ADMIN
    app.register_blueprint(admin_bp)

    # DISCOUNT
    app.register_blueprint(discount_bp)

    # COUPON
    app.register_blueprint(coupon_bp)

    # =========================
    # USER
    # =========================

    app.register_blueprint(user_bp)
    app.register_blueprint(chat_bp, url_prefix='/api/chat') 

