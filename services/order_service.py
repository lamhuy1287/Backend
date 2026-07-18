# services/order_service.py
from decimal import Decimal

from extensions import (
    db,
    socketio
)

from flask import (
    current_app,
    redirect
)

from models.cart import (
    Cart,
    CartItem
)

from models.order import (
    Order,
    OrderItem
)

from models.product import (
    ProductVariant
)

from utils.response import (
    success,
    error
)
from utils.momo import MomoUtil
from utils.vnpay import VNPayUtil
from utils.payos import PayOSUtil
from utils.discount_helper import (
    get_variant_sale_price
)
from services.coupon_service import (
    CouponService
)

from models.coupon import (
    Coupon
)

from models.user import User


class OrderService:

    # =====================================
    # SERIALIZE ORDER
    # =====================================

    @staticmethod
    def serialize_order(order):

        items_data = []

        for item in order.items:

            variant = item.variant

            product = None
            image = None  # Thêm biến lưu ảnh

            if variant:
                product = variant.product
                
                # Lấy ảnh từ ProductImage (lấy ảnh đầu tiên)
                if product and product.images:
                    first_image = product.images[0]
                    image = first_image.image_url if first_image else None

            items_data.append({
                "id": item.id,
                "product_variant_id": item.product_variant_id,
                "quantity": item.quantity,
                "price": str(item.price),
                "subtotal": str(
                    Decimal(str(item.price))
                    * item.quantity
                ),
                "variant_name": (
                    variant.variant_name
                    if variant
                    else None
                ),
                "stock": (
                    variant.quantity
                    if variant
                    else 0
                ),
                "product_name": (
                    product.name
                    if product
                    else None
                ),
                "image": image  # Thêm trường image vào response
            })

        data = {
            "id": order.id,
            "user_id": order.user_id,
            "customer_name": order.customer_name,
            "phone": order.phone,
            "address": order.address,
            "note": order.note,
            "admin_note": order.admin_note,
            "total_price": str(order.total_price),
            "discount_amount": str(order.discount_amount),
            "coupon_code": order.coupon_code,
            "payment_method": order.payment_method,
            "payment_status": order.payment_status,
            "status": order.status,
            "shipping_provider": order.shipping_provider,
            "tracking_code": order.tracking_code,
            "created_at": (
                order.created_at.isoformat()
                if order.created_at
                else None
            ),
            "updated_at": (
                order.updated_at.isoformat()
                if order.updated_at
                else None
            ),
            "items": items_data
        }

        if order.payment_method == "bank_transfer":
            data["payment_provider"] = "payos"

        return data

    @staticmethod
    def emit_order_update(order):
        payload = {
            "order_id": order.id,
            "status": order.status,
            "payment_status": order.payment_status,
            "shipping_provider": getattr(order, "shipping_provider", None),
            "tracking_code": getattr(order, "tracking_code", None),
            "admin_note": getattr(order, "admin_note", None),
        }
        socketio.emit("order_updated", payload)
        return payload

    # =====================================
    # CHECKOUT (CHÍNH)
    # =====================================

    @staticmethod
    def checkout(user_id, data):

        if not data:
            return error("Request body is required")

        # =====================================
        # KIỂM TRA MUA NGAY (BUY NOW)
        # =====================================
        
        buy_now = data.get("buy_now", False)
        
        # Nếu là mua ngay, xử lý riêng
        if buy_now:
            return OrderService._checkout_buy_now(user_id, data)
        
        # =====================================
        # LOGIC CHECKOUT TỪ GIỎ HÀNG
        # =====================================

        customer_name = data.get("customer_name")
        phone = data.get("phone")
        address = data.get("address")
        payment_method = data.get("payment_method")
        coupon_code = data.get("coupon_code")
        note = data.get("note")
        remember_info = data.get("remember_info", False)
        selected_cart_item_ids = data.get("selected_cart_item_ids", [])

        if (
            not isinstance(selected_cart_item_ids, list)
            or len(selected_cart_item_ids) == 0
        ):
            return error("Please select products")

        selected_cart_item_ids = list(
            set(
                int(item)
                for item in selected_cart_item_ids
                if isinstance(item, (int, str))
                and str(item).isdigit()
            )
        )

        if len(selected_cart_item_ids) == 0:
            return error("Please select products")

        if not customer_name:
            return error("Customer name is required")

        if not phone:
            return error("Phone is required")

        if not address:
            return error("Address is required")

        if not payment_method:
            return error("Payment method is required")

        allowed_methods = ["cod", "vnpay", "momo", "bank_transfer"]

        if payment_method not in allowed_methods:
            return error("Invalid payment method")

        cart = Cart.query.filter_by(user_id=user_id).first()

        if not cart:
            return error("Cart not found")

        if len(cart.items) == 0:
            return error("Cart is empty")

        cart_items = CartItem.query.filter(
            CartItem.id.in_(selected_cart_item_ids),
            CartItem.cart_id == cart.id
        ).all()

        if len(cart_items) != len(selected_cart_item_ids):
            return error("Invalid or unauthorized cart items")

        subtotal = Decimal("0")

        for item in cart_items:

            variant = (
                ProductVariant.query
                .filter_by(id=item.product_variant_id)
                .with_for_update()
                .first()
            )

            if not variant:
                return error("Product variant not found")

            if item.quantity > variant.quantity:
                return error(f"{variant.variant_name} not enough stock")

            sale_price = Decimal(str(get_variant_sale_price(variant)))
            subtotal += sale_price * item.quantity

        discount_amount = Decimal("0")
        coupon = None

        # =========================
        # APPLY COUPON
        # =========================

        if coupon_code:

            coupon_result = CouponService.validate_coupon(
                code=coupon_code,
                user_id=user_id,
                order_total=float(subtotal)
            )

            if not coupon_result["is_valid"]:
                return error(coupon_result["message"])
            
            coupon = Coupon.query.filter_by(code=coupon_code.upper()).first()
            discount_amount = Decimal(str(coupon_result["discount_amount"]))

        # =========================
        # FINAL TOTAL
        # =========================

        final_total = subtotal - discount_amount

        # =========================
        # UPDATE USER PROFILE
        # =========================

        if remember_info:
            user = User.query.get(user_id)
            if user:
                user.name = customer_name
                user.phone = phone
                user.address = address

        order = Order(
            user_id=user_id,
            customer_name=customer_name,
            phone=phone,
            address=address,
            note=note,
            total_price=final_total,
            discount_amount=discount_amount,
            coupon_code=coupon_code,
            applied_coupon_id=(coupon.id if coupon_code and coupon else None),
            payment_method=payment_method,
            payment_status="pending",
            status="pending"
        )

        try:
            db.session.add(order)
            db.session.flush()

            for item in cart_items:
                variant = item.variant
                sale_price = Decimal(str(get_variant_sale_price(variant)))

                order_item = OrderItem(
                    order_id=order.id,
                    product_variant_id=variant.id,
                    quantity=item.quantity,
                    price=sale_price
                )
                db.session.add(order_item)
                variant.quantity -= item.quantity

            CartItem.query.filter(
                CartItem.id.in_(selected_cart_item_ids),
                CartItem.cart_id == cart.id
            ).delete(synchronize_session=False)

            db.session.commit()

            # =========================
            # INCREMENT COUPON USED
            # =========================

            if coupon_code:
                coupon = Coupon.query.filter_by(code=coupon_code.upper()).first()
                if coupon:
                    CouponService.increment_used_count(coupon.id)

            # =========================
            # REALTIME ORDER CREATED
            # =========================

            serialized_order = OrderService.serialize_order(order)
            socketio.emit("order_created", serialized_order)
            socketio.emit("new_order", serialized_order)

            # =========================
            # PAYMENT REDIRECT
            # =========================

            if payment_method == "momo":
                payment_data = MomoUtil.create_payment(order=order, amount=final_total)
                return success("Checkout initialized", payment_data)

            if payment_method == "vnpay":
                payment_data = VNPayUtil.create_payment(order=order, amount=final_total)
                return success("Checkout initialized", payment_data)

            if payment_method == "bank_transfer":
                payment_data = PayOSUtil.create_payment(order=order, amount=final_total)
                return success("Checkout initialized", payment_data)

            return success("Checkout success", {"order_id": order.id})

        except Exception as e:
            import traceback
            traceback.print_exc()
            db.session.rollback()
            return error(str(e))

    # =====================================
    # CHECKOUT MUA NGAY (BUY NOW)
    # =====================================

    @staticmethod
    def _checkout_buy_now(user_id, data):
        """
        Xử lý checkout cho mua ngay (không qua giỏ hàng)
        """
        
        customer_name = data.get("customer_name")
        phone = data.get("phone")
        address = data.get("address")
        payment_method = data.get("payment_method")
        note = data.get("note")
        remember_info = data.get("remember_info", False)
        
        # Dữ liệu sản phẩm mua ngay
        product_variant_id = data.get("product_variant_id")
        quantity = data.get("quantity")
        price = data.get("price")
        
        # Validation
        if not customer_name:
            return error("Customer name is required")
        
        if not phone:
            return error("Phone is required")
        
        if not address:
            return error("Address is required")
        
        if not payment_method:
            return error("Payment method is required")
        
        allowed_methods = ["cod", "vnpay", "momo", "bank_transfer"]
        if payment_method not in allowed_methods:
            return error("Invalid payment method")
        
        if not product_variant_id:
            return error("Product variant is required")
        
        if not quantity or quantity <= 0:
            return error("Invalid quantity")
        
        # Lấy thông tin variant
        variant = ProductVariant.query.filter_by(
            id=product_variant_id
        ).with_for_update().first()
        
        if not variant:
            return error("Product variant not found")
        
        if quantity > variant.quantity:
            return error(f"{variant.variant_name} not enough stock")
        
        # Tính giá (ưu tiên giá đã được gửi lên)
        if price:
            sale_price = Decimal(str(price))
        else:
            sale_price = Decimal(str(get_variant_sale_price(variant)))
        
        subtotal = sale_price * quantity
        discount_amount = Decimal("0")
        final_total = subtotal
        
        # =========================
        # UPDATE USER PROFILE
        # =========================
        if remember_info:
            user = User.query.get(user_id)
            if user:
                user.name = customer_name
                user.phone = phone
                user.address = address
        
        # =========================
        # TẠO ĐƠN HÀNG
        # =========================
        order = Order(
            user_id=user_id,
            customer_name=customer_name,
            phone=phone,
            address=address,
            note=note,
            total_price=final_total,
            discount_amount=discount_amount,
            payment_method=payment_method,
            payment_status="pending",
            status="pending"
        )
        
        try:
            db.session.add(order)
            db.session.flush()
            
            # Tạo order item
            order_item = OrderItem(
                order_id=order.id,
                product_variant_id=variant.id,
                quantity=quantity,
                price=sale_price
            )
            db.session.add(order_item)
            
            # Trừ stock
            variant.quantity -= quantity
            
            db.session.commit()
            
            # =========================
            # REALTIME ORDER CREATED
            # =========================
            serialized_order = OrderService.serialize_order(order)
            socketio.emit("order_created", serialized_order)
            socketio.emit("new_order", serialized_order)
            
            # =========================
            # XỬ LÝ THANH TOÁN
            # =========================
            if payment_method == "momo":
                payment_data = MomoUtil.create_payment(
                    order=order,
                    amount=final_total
                )
                return success("Checkout initialized", payment_data)
            
            if payment_method == "vnpay":
                payment_data = VNPayUtil.create_payment(
                    order=order,
                    amount=final_total
                )
                return success("Checkout initialized", payment_data)
            
            if payment_method == "bank_transfer":
                payment_data = PayOSUtil.create_payment(
                    order=order,
                    amount=final_total
                )
                return success("Checkout initialized", payment_data)
            
            return success(
                "Checkout success",
                {"order_id": order.id}
            )
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            db.session.rollback()
            return error(str(e))

    # =====================================
    # USER - GET MY ORDERS
    # =====================================

    @staticmethod
    def get_orders(user_id):

        orders = (
            Order.query
            .filter_by(user_id=user_id)
            .order_by(Order.created_at.desc())
            .all()
        )

        data = []

        for order in orders:
            data.append({
                "id": order.id,
                "total_price": str(order.total_price),
                "discount_amount": str(order.discount_amount),
                "payment_method": order.payment_method,
                "payment_status": order.payment_status,
                "status": order.status,
                "created_at": (
                    order.created_at.isoformat()
                    if order.created_at
                    else None
                )
            })

        return success("My orders", data)

    # =====================================
    # USER - ORDER DETAIL
    # =====================================

    @staticmethod
    def get_order_detail(user_id, order_id):

        order = Order.query.filter_by(
            id=order_id,
            user_id=user_id
        ).first()

        if not order:
            return error("Order not found", 404)

        return success(
            "Order detail",
            OrderService.serialize_order(order)
        )

    # =====================================
    # ADMIN - GET ALL ORDERS
    # =====================================

    @staticmethod
    def get_all_orders():

        orders = Order.query.order_by(Order.created_at.desc()).all()

        data = [OrderService.serialize_order(order) for order in orders]

        return success("All orders", data)

    # =====================================
    # ADMIN - GET ORDER DETAIL
    # =====================================

    @staticmethod
    def get_admin_order_detail(order_id):

        order = Order.query.get(order_id)

        if not order:
            return error("Order not found", 404)

        return success(
            "Order detail",
            OrderService.serialize_order(order)
        )

    # =====================================
    # USER - REQUEST RETURN
    # =====================================

    @staticmethod
    def request_return(user_id, order_id, data):

        if not data:
            return error("Request body is required")

        order = Order.query.filter_by(
            id=order_id,
            user_id=user_id
        ).first()

        if not order:
            return error("Order not found", 404)

        if order.status != "shipping":
            return error("Only shipping orders can be returned")

        note = data.get("note")

        if not note:
            return error("Return reason is required")

        try:
            order.status = "return_requested"
            order.admin_note = note
            db.session.commit()

            OrderService.emit_order_update(order)

            return success("Return request submitted")

        except Exception as e:
            db.session.rollback()
            return error(str(e))

    # =====================================
    # ADMIN - UPDATE ORDER STATUS
    # =====================================

    @staticmethod
    def update_order_status(order_id, data):

        if not data:
            return error("Request body is required")

        order = Order.query.get(order_id)

        if not order:
            return error("Order not found", 404)

        status = data.get("status")
        shipping_provider = data.get("shipping_provider")
        tracking_code = data.get("tracking_code")

        allowed_status = [
            "pending",
            "confirmed",
            "shipping",
            "return_requested",
            "completed",
            "cancelled"
        ]

        if status not in allowed_status:
            return error("Invalid status")

        if status == "cancelled":
            return error("Use admin cancel endpoint")

        if status == "shipping":
            if not shipping_provider:
                return error("Shipping provider is required")
            if not tracking_code:
                return error("Tracking code is required")
            order.shipping_provider = shipping_provider
            order.tracking_code = tracking_code

        try:
            old_status = order.status
            order.status = status

            if status == "completed":
                order.payment_status = "paid"
            elif status == "cancelled":
                order.payment_status = "failed"

            if old_status != "cancelled" and status == "cancelled":
                for item in order.items:
                    variant = item.variant
                    if variant:
                        variant.quantity += item.quantity

            db.session.commit()

            OrderService.emit_order_update(order)

            return success(
                "Update order status success",
                {
                    "status": order.status,
                    "payment_status": order.payment_status,
                    "shipping_provider": order.shipping_provider,
                    "tracking_code": order.tracking_code
                }
            )

        except Exception as e:
            db.session.rollback()
            return error(str(e))

    # =====================================
    # ADMIN - UPDATE PAYMENT STATUS
    # =====================================

    @staticmethod
    def update_payment_status(order_id, data):

        if not data:
            return error("Request body is required")

        order = Order.query.get(order_id)

        if not order:
            return error("Order not found", 404)

        payment_status = data.get("payment_status")

        allowed_payment_status = ["pending", "paid", "failed"]

        if payment_status not in allowed_payment_status:
            return error("Invalid payment status")

        try:
            order.payment_status = payment_status

            if payment_status == "paid":
                order.status = "confirmed"
            elif payment_status == "failed":
                if order.status != "cancelled":
                    for item in order.items:
                        variant = item.variant
                        if variant:
                            variant.quantity += item.quantity
                order.status = "cancelled"

            db.session.commit()

            OrderService.emit_order_update(order)

            return success("Update payment status success")

        except Exception as e:
            db.session.rollback()
            return error(str(e))

    # =====================================
    # ADMIN - CANCEL ORDER
    # =====================================

    @staticmethod
    def admin_cancel_order(order_id, data):

        if not data:
            return error("Request body is required")

        order = Order.query.get(order_id)

        if not order:
            return error("Order not found", 404)

        if order.status not in ["pending", "confirmed", "return_requested"]:
            return error("Only pending, confirmed, or return_requested orders can be cancelled")

        admin_note = data.get("admin_note")

        if not admin_note:
            return error("Admin note is required")

        try:
            order.status = "cancelled"
            order.payment_status = "failed"
            order.admin_note = admin_note

            for item in order.items:
                variant = item.variant
                if variant:
                    variant.quantity += item.quantity

            db.session.commit()

            OrderService.emit_order_update(order)

            return success("Order cancelled successfully")

        except Exception as e:
            db.session.rollback()
            return error(str(e))

    # =====================================
    # ADMIN - DELETE ORDER
    # =====================================

    @staticmethod
    def delete_order(order_id):

        order = Order.query.get(order_id)

        if not order:
            return error("Order not found", 404)

        try:
            db.session.delete(order)
            db.session.commit()
            return success("Delete order success")

        except Exception as e:
            db.session.rollback()
            return error(str(e))

    # =====================================
    # USER - CANCEL ORDER
    # =====================================

    @staticmethod
    def cancel_order(user_id, order_id):

        order = Order.query.filter_by(
            id=order_id,
            user_id=user_id
        ).first()

        if not order:
            return error("Order not found", 404)

        if order.status != "pending":
            return error("Only pending orders can be cancelled")

        try:
            order.status = "cancelled"
            order.payment_status = "failed"

            for item in order.items:
                variant = item.variant
                if variant:
                    variant.quantity += item.quantity

            db.session.commit()

            socketio.emit(
                "order_updated",
                {
                    "order_id": order.id,
                    "status": order.status,
                    "payment_status": order.payment_status
                }
            )

            return success("Order cancelled successfully")

        except Exception as e:
            db.session.rollback()
            return error(str(e))

    # =====================================
    # PAYOS WEBHOOK
    # =====================================

    @staticmethod
    def handle_payos_webhook(data):

        if not data:
            return error("Request body is required")

        if not PayOSUtil.verify_webhook(data):
            return error("Invalid signature")

        payload = data.get("data", {})
        order_id = payload.get("orderCode")

        if not order_id:
            return error("orderCode required")

        order = Order.query.get(order_id)

        if not order:
            return error("Order not found")

        # idempotent
        if order.payment_status == "paid":
            return success("already processed")

        try:
            order.payment_status = "paid"
            order.status = "confirmed"
            db.session.commit()

            OrderService.emit_order_update(order)

            return success("Payment success")

        except Exception as e:
            db.session.rollback()
            return error(str(e))

    # =====================================
    # MOMO CALLBACK
    # =====================================

    @staticmethod
    def handle_momo_callback(data):

        if not data:
            return error("Request body is required")

        momo_order_id = data.get("orderId")
        result_code = data.get("resultCode")
        message = data.get("message")

        if not momo_order_id:
            return error("orderId is required")

        try:
            order_id = int(momo_order_id.split("-")[0])
        except (TypeError, ValueError, AttributeError):
            return error("Invalid orderId")

        order = Order.query.get(order_id)

        if not order:
            return error("Order not found", 404)

        try:
            result_code = int(result_code)
        except (TypeError, ValueError):
            return error("resultCode must be an integer")

        try:
            if result_code == 0:
                order.payment_status = "paid"
                order.status = "confirmed"
            else:
                if order.status != "cancelled":
                    for item in order.items:
                        variant = item.variant
                        if variant:
                            variant.quantity += item.quantity
                order.payment_status = "failed"
                order.status = "cancelled"

            db.session.commit()

            OrderService.emit_order_update(order)

            return success(
                "MoMo callback processed",
                {
                    "order_id": order.id,
                    "status": order.status,
                    "payment_status": order.payment_status,
                    "message": message
                }
            )

        except Exception as e:
            db.session.rollback()
            return error(str(e))

    # =====================================
    # VNPAY CALLBACK
    # =====================================

    @staticmethod
    def handle_vnpay_callback(data):

        if not data:
            return error("Request params required")

        if not VNPayUtil.verify_signature(data):
            return error("Invalid signature")

        order_id = data.get("vnp_TxnRef")

        if not order_id:
            return error("vnp_TxnRef required")

        order = Order.query.get(order_id)

        if not order:
            return error("Order not found", 404)

        if order.payment_status == "paid":
            return redirect(current_app.config["VNPAY_FRONTEND_SUCCESS_URL"])

        try:
            response_code = data.get("vnp_ResponseCode")
            transaction_status = data.get("vnp_TransactionStatus")

            if response_code == "00" and transaction_status == "00":
                order.payment_status = "paid"
                order.status = "confirmed"
                redirect_url = current_app.config["VNPAY_FRONTEND_SUCCESS_URL"]
            else:
                if order.status != "cancelled":
                    for item in order.items:
                        variant = item.variant
                        if variant:
                            variant.quantity += item.quantity
                order.payment_status = "failed"
                order.status = "cancelled"
                redirect_url = current_app.config["VNPAY_FRONTEND_CANCEL_URL"]

            db.session.commit()

            OrderService.emit_order_update(order)

            return redirect(redirect_url)

        except Exception as e:
            db.session.rollback()
            return error(str(e))