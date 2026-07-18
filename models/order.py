
# models/order.py

from extensions import db


class Order(db.Model):

    __tablename__ = 'orders'

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    user_id = db.Column(
        db.BigInteger,
        db.ForeignKey(
            'users.id',
            ondelete='SET NULL'
        ),
        index=True
    )

    customer_name = db.Column(
        db.String(255)
    )

    phone = db.Column(
        db.String(20)
    )

    address = db.Column(
        db.Text
    )

    # =========================
    # CUSTOMER NOTE
    # =========================

    note = db.Column(
        db.Text,
        nullable=True
    )

    # =========================
    # ADMIN NOTE
    # =========================

    admin_note = db.Column(
        db.Text,
        nullable=True
    )

    total_price = db.Column(
        db.Numeric(12, 2),
        db.CheckConstraint(
            'total_price >= 0'
        )
    )

    discount_amount = db.Column(
        db.Numeric(12, 2),
        db.CheckConstraint(
            'discount_amount >= 0'
        ),
        default=0
    )

    coupon_code = db.Column(
        db.String(50)
    )

    applied_coupon_id = db.Column(
        db.BigInteger,
        db.ForeignKey(
            'coupons.id',
            ondelete='SET NULL'
        ),
        index=True
    )

    status = db.Column(

        db.Enum(
            'pending',
            'confirmed',
            'shipping',
            'return_requested',
            'completed',
            'cancelled'
        ),

        default='pending',

        index=True
    )


    payment_method = db.Column(

        db.Enum(
            'cod',
            'vnpay',
            'momo',
            'bank_transfer'
        )

    )

    payment_status = db.Column(

        db.Enum(
            'pending',
            'paid',
            'failed'
        ),

        default='pending'

    )

    # =========================
    # SHIPPING
    # =========================

    shipping_provider = db.Column(
        db.String(100),
        nullable=True
    )

    tracking_code = db.Column(
        db.String(100),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=db.func.current_timestamp(),
        index=True
    )

    updated_at = db.Column(
        db.DateTime,
        default=db.func.current_timestamp(),
        onupdate=db.func.current_timestamp()
    )

    # =========================
    # RELATIONSHIPS
    # =========================

    items = db.relationship(
        'OrderItem',
        backref='order',
        cascade="all, delete-orphan"
    )

    user = db.relationship(
        'User',
        backref='orders'
    )

    coupon = db.relationship(
        'Coupon'
    )


class OrderItem(db.Model):

    __tablename__ = 'order_items'

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    order_id = db.Column(
        db.BigInteger,
        db.ForeignKey(
            'orders.id',
            ondelete='CASCADE'
        ),
        index=True
    )

    product_variant_id = db.Column(
        db.BigInteger,
        db.ForeignKey(
            'product_variants.id',
            ondelete='SET NULL'
        ),
        index=True
    )

    quantity = db.Column(
        db.Integer,
        db.CheckConstraint(
            'quantity > 0'
        ),
        nullable=False
    )

    price = db.Column(
        db.Numeric(12, 2),
        db.CheckConstraint(
            'price >= 0'
        ),
        nullable=False
    )

    variant = db.relationship(
        'ProductVariant'
    )

