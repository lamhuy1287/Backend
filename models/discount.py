from extensions import db

class Discount(db.Model):
    __tablename__ = 'discounts'
    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    
    # =========================
    # CÁC TRƯỜNG HIỆN TẠI (GIỮ NGUYÊN)
    # =========================
    discount_type = db.Column(db.Enum('percent', 'fixed'), nullable=False)
    discount_value = db.Column(db.Numeric(10, 2), db.CheckConstraint('discount_value >= 0'), nullable=False)
    start_at = db.Column(db.DateTime)
    end_at = db.Column(db.DateTime)
    priority = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    
    # =========================
    # TRƯỜNG CŨ (SẼ THAY ĐỔI)
    # =========================
    # CHUYỂN TỪ nullable=False SANG nullable=True
    # VÌ GIỜ CÓ THỂ ÁP DỤNG CHO PRODUCT HOẶC CATEGORY
    product_variant_id = db.Column(db.BigInteger, db.ForeignKey('product_variants.id', ondelete='CASCADE'), nullable=True, index=True)
    
    # =========================
    # CÁC TRƯỜNG MỚI THÊM
    # =========================
    discount_level = db.Column(db.Enum('variant', 'product', 'category'), nullable=False, default='variant')
    
    # Áp dụng cho tất cả biến thể của sản phẩm
    product_id = db.Column(db.BigInteger, db.ForeignKey('products.id', ondelete='CASCADE'), nullable=True, index=True)
    
    # Áp dụng cho toàn bộ danh mục
    category_id = db.Column(db.BigInteger, db.ForeignKey('categories.id', ondelete='CASCADE'), nullable=True, index=True)
    
    # Flags đánh dấu
    apply_to_all_variants = db.Column(db.Boolean, default=False)
    apply_to_all_products = db.Column(db.Boolean, default=False)
    
    # =========================
    # RELATIONSHIPS
    # =========================
    variant = db.relationship('ProductVariant', backref='discounts', foreign_keys=[product_variant_id])
    product = db.relationship('Product', backref='discounts', foreign_keys=[product_id])
    category = db.relationship('Category', backref='discounts', foreign_keys=[category_id])

    # =========================
    # INDEXES
    # =========================
    __table_args__ = (
        db.Index('idx_active_time', 'product_variant_id', 'start_at', 'end_at', 'is_active'),
        db.Index('idx_discount_level', 'discount_level', 'is_active'),
        db.Index('idx_product_discount', 'product_id', 'is_active'),
        db.Index('idx_category_discount', 'category_id', 'is_active'),
        db.CheckConstraint(
            '(discount_level = "variant" AND product_variant_id IS NOT NULL) OR '
            '(discount_level = "product" AND product_id IS NOT NULL) OR '
            '(discount_level = "category" AND category_id IS NOT NULL)',
            name='chk_discount_level_valid'
        ),
    )
    
    # =========================
    # METHODS
    # =========================
    
    def to_dict(self):
        """Chuyển đối tượng thành dictionary"""
        return {
            'id': self.id,
            'discount_level': self.discount_level,
            'discount_type': self.discount_type,
            'discount_value': float(self.discount_value) if self.discount_value else 0,
            'start_at': self.start_at.isoformat() if self.start_at else None,
            'end_at': self.end_at.isoformat() if self.end_at else None,
            'priority': self.priority,
            'is_active': self.is_active,
            'product_variant_id': self.product_variant_id,
            'product_id': self.product_id,
            'category_id': self.category_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
    
    def is_valid_now(self):
        """Kiểm tra discount có đang hiệu lực không"""
        from datetime import datetime
        now = datetime.now()
        
        if not self.is_active:
            return False
        
        if self.start_at and self.start_at > now:
            return False
        
        if self.end_at and self.end_at < now:
            return False
        
        return True
    
    def calculate_final_price(self, original_price):
        """Tính giá sau khi giảm"""
        if not self.is_valid_now():
            return original_price
        
        if self.discount_type == 'percent':
            return original_price * (1 - float(self.discount_value) / 100)
        else:  # fixed
            return max(0, original_price - float(self.discount_value))
    
    def get_discount_amount(self, original_price):
        """Tính số tiền được giảm"""
        final_price = self.calculate_final_price(original_price)
        return original_price - final_price