# utils/discount_helper.py
from decimal import Decimal
from datetime import datetime
from models.discount import Discount


def get_active_discount(variant_id):
    """
    Lấy discount có hiệu lực cho 1 variant.
    
    Điều kiện:
    - is_active = True
    - nằm trong thời gian hiệu lực
    - ưu tiên priority cao nhất
    
    Args:
        variant_id: ID của product variant
        
    Returns:
        Discount object hoặc None
    """
    now = datetime.now()
    
    discount = Discount.query.filter(
        Discount.product_variant_id == variant_id,
        Discount.is_active == True,
        Discount.start_at <= now,
        Discount.end_at >= now
    ).order_by(
        Discount.priority.desc()
    ).first()
    
    return discount


def calculate_discount_price(price, discount):
    """
    Tính giá sau giảm.
    
    Ví dụ:
    - price: 1000000
    - discount: 10% (percent)
    - kết quả: 900000
    
    Args:
        price: Giá gốc (có thể là Decimal hoặc số)
        discount: Discount object
        
    Returns:
        Decimal: Giá sau giảm
    """
    if not discount:
        return Decimal(str(price))
    
    price_decimal = Decimal(str(price))
    discount_value = Decimal(str(discount.discount_value))
    
    if discount.discount_type == "percent":
        discount_amount = price_decimal * (discount_value / 100)
    else:  # fixed
        discount_amount = discount_value
    
    sale_price = price_decimal - discount_amount
    
    # Đảm bảo giá không âm
    if sale_price < 0:
        sale_price = Decimal("0")
    
    return sale_price


def get_variant_sale_price(variant):
    """
    Lấy giá sale (sau giảm) của 1 variant.
    
    Args:
        variant: ProductVariant object
        
    Returns:
        Decimal: Giá sau giảm
    """
    discount = get_active_discount(variant.id)
    return calculate_discount_price(variant.price, discount)
