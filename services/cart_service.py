# services/cart_service.py

from decimal import Decimal

from extensions import db, socketio

from models.cart import (
    Cart,
    CartItem
)

from models.product import (
    ProductVariant
)

from utils.response import (
    success,
    error
)

from utils.discount_helper import (
    get_active_discount,
    get_variant_sale_price
)


class CartService:

    # =====================================
    # SERIALIZE CART
    # =====================================

    @staticmethod
    def serialize_cart(cart):

        items_data = []

        total_quantity = 0

        total_price = Decimal("0")

        for item in cart.items:

            variant = item.variant

            if not variant:
                continue

            product = variant.product

            sale_price = get_variant_sale_price(
                variant
            )

            subtotal = (
                Decimal(str(sale_price))
                * item.quantity
            )

            total_quantity += item.quantity

            total_price += subtotal

            thumbnail = None

            if (
                product
                and product.images
                and len(product.images) > 0
            ):
                thumbnail = (
                    product.images[0].image_url
                )

            discount = get_active_discount(
                variant.id
            )

            items_data.append({

                "id": item.id,

                "quantity": item.quantity,

                "subtotal": str(subtotal),

                "variant": {
                    "id": variant.id,
                    "variant_name": variant.variant_name,
                    "price": str(variant.price),
                    "sale_price": str(sale_price),
                    "discount": {
                        "id": discount.id,
                        "type": discount.discount_type,
                        "value": str(discount.discount_value)
                    } if discount else None,
                    "stock": variant.quantity
                },

                "product": {
                    "id": product.id,
                    "name": product.name,
                    "thumbnail": thumbnail
                }
            })

        return {
            "id": cart.id,
            "items": items_data,
            "total_quantity": total_quantity,
            "total_price": str(total_price)
        }

    # =====================================
    # GET CART
    # =====================================

    @staticmethod
    def get_cart(user_id):

        cart = Cart.query.filter_by(
            user_id=user_id
        ).first()

        if not cart:

            cart = Cart(
                user_id=user_id
            )

            db.session.add(cart)

            db.session.commit()

        return success(
            "Cart detail",
            CartService.serialize_cart(cart)
        )

    # =====================================
    # ADD ITEM
    # =====================================

    @staticmethod
    def add_item(user_id, data):

        if not data:
            return error("Request body is required")

        product_variant_id = data.get(
            "product_variant_id"
        )

        quantity = data.get(
            "quantity"
        )

        if not product_variant_id:
            return error(
                "Product variant is required"
            )

        if quantity is None:
            return error(
                "Quantity is required"
            )

        try:

            quantity = int(quantity)

            if quantity <= 0:
                return error(
                    "Quantity must be greater than 0"
                )

        except:
            return error(
                "Quantity must be integer"
            )

        variant = ProductVariant.query.get(
            product_variant_id
        )

        if not variant:
            return error(
                "Variant not found"
            )

        cart = Cart.query.filter_by(
            user_id=user_id
        ).first()

        if not cart:

            cart = Cart(
                user_id=user_id
            )

            db.session.add(cart)

            db.session.flush()

        existing_item = CartItem.query.filter_by(
            cart_id=cart.id,
            product_variant_id=product_variant_id
        ).first()

        if existing_item:

            new_quantity = (
                existing_item.quantity
                + quantity
            )

            if new_quantity > variant.quantity:
                return error(
                    "Not enough stock"
                )

            existing_item.quantity = new_quantity

        else:

            if quantity > variant.quantity:
                return error(
                    "Not enough stock"
                )

            cart_item = CartItem(
                cart_id=cart.id,
                product_variant_id=product_variant_id,
                quantity=quantity
            )

            db.session.add(cart_item)

        db.session.commit()

        socketio.emit(
            "cart_updated",
            {"user_id": user_id},
            room=f"user_{user_id}"
        )

        return success(
            "Add to cart success"
        )

    # =====================================
    # UPDATE ITEM
    # =====================================

    @staticmethod
    def update_item(
        user_id,
        item_id,
        data
    ):

        if not data:
            return error("Request body is required")

        quantity = data.get(
            "quantity"
        )

        if quantity is None:
            return error(
                "Quantity is required"
            )

        try:

            quantity = int(quantity)

            if quantity <= 0:
                return error(
                    "Quantity must be greater than 0"
                )

        except:
            return error(
                "Quantity must be integer"
            )

        item = CartItem.query.get(
            item_id
        )

        if not item:
            return error(
                "Cart item not found"
            )

        if item.cart.user_id != user_id:
            return error(
                "Unauthorized"
            )

        variant = item.variant

        if quantity > variant.quantity:
            return error(
                "Not enough stock"
            )

        item.quantity = quantity

        db.session.commit()

        socketio.emit(
            "cart_updated",
            {"user_id": user_id},
            room=f"user_{user_id}"
        )

        return success(
            "Update cart item success"
        )

    # =====================================
    # REMOVE ITEM
    # =====================================

    @staticmethod
    def remove_item(
        user_id,
        item_id
    ):

        item = CartItem.query.get(
            item_id
        )

        if not item:
            return error(
                "Cart item not found"
            )

        if item.cart.user_id != user_id:
            return error(
                "Unauthorized"
            )

        db.session.delete(item)

        db.session.commit()

        socketio.emit(
            "cart_updated",
            {"user_id": user_id},
            room=f"user_{user_id}"
        )

        return success(
            "Remove cart item success"
        )

    # =====================================
    # CLEAR CART
    # =====================================

    @staticmethod
    def clear_cart(user_id):

        cart = Cart.query.filter_by(
            user_id=user_id
        ).first()

        if not cart:
            return error(
                "Cart not found"
            )

        CartItem.query.filter_by(
            cart_id=cart.id
        ).delete()

        db.session.commit()

        socketio.emit(
            "cart_updated",
            {"user_id": user_id},
            room=f"user_{user_id}"
        )

        return success(
            "Clear cart success"
        )