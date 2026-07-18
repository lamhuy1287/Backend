# routes/coupon_routes.py
from flask import (
    Blueprint,
    request,
    jsonify
)

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from services.coupon_service import (
    CouponService
)

coupon_bp = Blueprint(
    "coupon",
    __name__
)

# =====================================
# CREATE COUPON
# =====================================

@coupon_bp.route(
    "/api/admin/coupons",
    methods=["POST"]
)
@jwt_required()
def create_coupon():

    data = request.get_json()

    if not data:

        return jsonify({
            "success": False,
            "message": "Missing data"
        }), 400

    result = CouponService.create_coupon(
        data
    )

    return jsonify(result), (
        201 if result["success"] else 400
    )

# =====================================
# GET ALL COUPONS
# =====================================

@coupon_bp.route(
    "/api/admin/coupons",
    methods=["GET"]
)
@jwt_required()
def get_coupons():

    active_only = (
        request.args.get(
            "active_only",
            "false"
        ).lower() == "true"
    )

    page = int(
        request.args.get("page", 1)
    )

    per_page = int(
        request.args.get("per_page", 20)
    )

    result = CouponService.get_all_coupons(
        active_only,
        page,
        per_page
    )

    return jsonify(result)

# =====================================
# GET COUPON DETAIL
# =====================================

@coupon_bp.route(
    "/api/admin/coupons/<int:coupon_id>",
    methods=["GET"]
)
@jwt_required()
def get_coupon(coupon_id):

    result = CouponService.get_coupon_by_id(
        coupon_id
    )

    return jsonify(result), (
        200 if result["success"] else 404
    )

# =====================================
# UPDATE COUPON
# =====================================

@coupon_bp.route(
    "/api/admin/coupons/<int:coupon_id>",
    methods=["PUT"]
)
@jwt_required()
def update_coupon(coupon_id):

    data = request.get_json()

    result = CouponService.update_coupon(
        coupon_id,
        data
    )

    return jsonify(result), (
        200 if result["success"] else 400
    )


# =====================================
# TOGGLE COUPON
# =====================================

@coupon_bp.route(
    "/api/admin/coupons/<int:coupon_id>/toggle",
    methods=["PUT"]
)
@jwt_required()
def toggle_coupon(coupon_id):

    result = CouponService.toggle_coupon(
        coupon_id
    )

    return jsonify(result), (
        200 if result["success"] else 400
    )

# =====================================
# VALIDATE COUPON
# =====================================

@coupon_bp.route(
    "/api/validate-coupon",
    methods=["POST"]
)
@jwt_required()
def validate_coupon():

    data = request.get_json()

    if (
        not data or
        "code" not in data or
        "order_total" not in data
    ):

        return jsonify({
            "success": False,
            "message": "Missing code or order_total"
        }), 400

    user_id = int(
        get_jwt_identity()
    )

    result = CouponService.validate_coupon(
        code=data["code"],
        user_id=user_id,
        order_total=float(
            data["order_total"]
        )
    )

    status = (
        200 if result["is_valid"]
        else 400
    )

    return jsonify(result), status