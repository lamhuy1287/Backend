# models/coupon.py

from extensions import db

class Coupon(db.Model):

    __tablename__ = 'coupons'

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    code = db.Column(
        db.String(50),
        unique=True,
        nullable=False,
        index=True
    )

    discount_type = db.Column(
        db.Enum('percent', 'fixed'),
        nullable=False
    )

    discount_value = db.Column(
        db.Numeric(10, 2),
        db.CheckConstraint(
            'discount_value >= 0'
        ),
        nullable=False
    )

    min_order_value = db.Column(
        db.Numeric(12, 2),
        db.CheckConstraint(
            'min_order_value >= 0'
        )
    )

    max_discount = db.Column(
        db.Numeric(12, 2),
        db.CheckConstraint(
            'max_discount >= 0'
        )
    )

    usage_limit = db.Column(
        db.Integer
    )

    used_count = db.Column(
        db.Integer,
        default=0
    )

    is_one_time_per_user = db.Column(
        db.Boolean,
        default=False
    )

    start_at = db.Column(
        db.DateTime
    )

    end_at = db.Column(
        db.DateTime
    )

    is_active = db.Column(
        db.Boolean,
        default=True
    )

    created_at = db.Column(
        db.DateTime,
        default=db.func.current_timestamp()
    )

    __table_args__ = (
        db.Index(
            'idx_active_time',
            'start_at',
            'end_at',
            'is_active'
        ),
    )

    # =====================================
    # TO DICT
    # =====================================

    def to_dict(self):

        return {

            "id": self.id,

            "code": self.code,

            "discount_type":
                self.discount_type,

            "discount_value":
                float(self.discount_value),

            "min_order_value": (
                float(self.min_order_value)
                if self.min_order_value
                else None
            ),

            "max_discount": (
                float(self.max_discount)
                if self.max_discount
                else None
            ),

            "usage_limit":
                self.usage_limit,

            "used_count":
                self.used_count,

            "is_one_time_per_user":
                self.is_one_time_per_user,

            "start_at": (
                self.start_at.isoformat()
                if self.start_at
                else None
            ),

            "end_at": (
                self.end_at.isoformat()
                if self.end_at
                else None
            ),

            "is_active":
                self.is_active,

            "created_at": (
                self.created_at.isoformat()
                if self.created_at
                else None
            )
        }