# models/user.py

from extensions import db

class User(db.Model):

    __tablename__ = 'users'

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    name = db.Column(
        db.String(255),
        nullable=False
    )

    email = db.Column(
        db.String(255),
        nullable=False,
        unique=True,
        index=True
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    # =========================
    # NEW FIELDS
    # =========================

    phone = db.Column(
        db.String(20),
        nullable=True
    )

    address = db.Column(
        db.Text,
        nullable=True
    )

    # =========================
    # ROLE
    # =========================

    role = db.Column(
        db.Enum('user', 'admin'),
        default='user'
    )

    # =========================
    # TIMESTAMP
    # =========================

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

    # =========================
    # RELATIONSHIPS
    # =========================

    cart = db.relationship(
        'Cart',
        backref='user',
        uselist=False,
        cascade="all, delete-orphan"
    )

