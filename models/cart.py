# models/cart.py

from extensions import db


class Cart(db.Model):

    __tablename__ = 'carts'

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    user_id = db.Column(
        db.BigInteger,
        db.ForeignKey(
            'users.id',
            ondelete='CASCADE'
        ),
        unique=True,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=db.func.current_timestamp()
    )

    updated_at = db.Column(
        db.DateTime,
        default=db.func.current_timestamp(),
        onupdate=db.func.current_timestamp()
    )

    items = db.relationship(
        'CartItem',
        backref='cart',
        cascade="all, delete-orphan"
    )


class CartItem(db.Model):

    __tablename__ = 'cart_items'

    __table_args__ = (
        db.UniqueConstraint(
            'cart_id',
            'product_variant_id',
            name='uq_cart_variant'
        ),
    )

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    cart_id = db.Column(
        db.BigInteger,
        db.ForeignKey(
            'carts.id',
            ondelete='CASCADE'
        ),
        nullable=False,
        index=True
    )

    product_variant_id = db.Column(
        db.BigInteger,
        db.ForeignKey(
            'product_variants.id',
            ondelete='CASCADE'
        ),
        nullable=False,
        index=True
    )

    quantity = db.Column(
        db.Integer,
        db.CheckConstraint('quantity > 0'),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=db.func.current_timestamp()
    )

    updated_at = db.Column(
        db.DateTime,
        default=db.func.current_timestamp(),
        onupdate=db.func.current_timestamp()
    )

    variant = db.relationship(
        'ProductVariant'
    )