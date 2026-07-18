# models/product.py

from extensions import db


class Product(db.Model):

    __tablename__ = 'products'

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    category_id = db.Column(
        db.BigInteger,
        db.ForeignKey(
            'categories.id',
            ondelete='SET NULL'
        ),
        index=True
    )

    brand_id = db.Column(
        db.BigInteger,
        db.ForeignKey(
            'brands.id',
            ondelete='SET NULL'
        ),
        index=True
    )

    name = db.Column(
        db.String(255),
        nullable=False
    )

    description = db.Column(
        db.Text
    )

    product_code = db.Column(
        db.String(100),
        unique=True,
        nullable=False,
        index=True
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

    deleted_at = db.Column(
        db.DateTime,
        nullable=True
    )

    # =====================================
    # RELATIONSHIPS
    # =====================================

    category = db.relationship(
        "Category",
        backref="products"
    )

    brand = db.relationship(
        "Brand",
        backref="products"
    )

    variants = db.relationship(
        'ProductVariant',
        backref='product',
        cascade="all, delete-orphan"
    )

    images = db.relationship(
        'ProductImage',
        backref='product',
        cascade="all, delete-orphan"
    )

class ProductVariant(db.Model):
    __tablename__ = 'product_variants'
    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    product_id = db.Column(db.BigInteger, db.ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True)
    variant_name = db.Column(db.String(255))
    price = db.Column(db.Numeric(12, 2), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    deleted_at = db.Column(db.DateTime, nullable=True)

class ProductImage(db.Model):
    __tablename__ = 'product_images'
    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    product_id = db.Column(db.BigInteger, db.ForeignKey('products.id', ondelete='CASCADE'), index=True)
    image_url = db.Column(db.Text)
    deleted_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())