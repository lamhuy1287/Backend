# services/coupon_service.py
from extensions import db
from models.coupon import Coupon
from models.order import Order  
from datetime import datetime

class CouponService:
    
    @staticmethod
    def create_coupon(data):
        """Tạo mã giảm giá mới"""
        # Kiểm tra mã đã tồn tại
        existing = Coupon.query.filter_by(code=data['code'].upper()).first()
        if existing:
            return {'success': False, 'message': f'Mã {data["code"]} đã tồn tại'}
        
        # Tạo mới
        coupon = Coupon(
            code=data['code'].upper(),
            discount_type=data['discount_type'],
            discount_value=data['discount_value'],
            min_order_value=data.get('min_order_value'),
            max_discount=data.get('max_discount'),
            usage_limit=data.get('usage_limit'),
            is_one_time_per_user=data.get('is_one_time_per_user', False),
            start_at=datetime.fromisoformat(data['start_at']) if data.get('start_at') else None,
            end_at=datetime.fromisoformat(data['end_at']) if data.get('end_at') else None,
            is_active=data.get('is_active', True)
        )
        
        try:
            db.session.add(coupon)
            db.session.commit()
            return {'success': True, 'coupon': coupon.to_dict()}
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}
    
    @staticmethod
    def get_all_coupons(active_only=False, page=1, per_page=20):
        """Lấy danh sách coupon"""
        query = Coupon.query
        if active_only:
            query = query.filter_by(is_active=True)
        
        pagination = query.order_by(Coupon.created_at.desc()).paginate(page=page, per_page=per_page)
        
        return {
            'success': True,
            'coupons': [c.to_dict() for c in pagination.items],
            'total': pagination.total,
            'page': page,
            'pages': pagination.pages
        }
    
    @staticmethod
    def get_coupon_by_id(coupon_id):
        """Lấy coupon theo ID"""
        coupon = Coupon.query.get(coupon_id)
        if not coupon:
            return {'success': False, 'message': 'Không tìm thấy'}
        return {'success': True, 'coupon': coupon.to_dict()}
    
    @staticmethod
    def update_coupon(coupon_id, data):
        """Cập nhật coupon"""
        coupon = Coupon.query.get(coupon_id)
        if not coupon:
            return {'success': False, 'message': 'Không tìm thấy'}
        
        # Cập nhật các trường
        if 'code' in data:
            coupon.code = data['code'].upper()
        if 'discount_type' in data:
            coupon.discount_type = data['discount_type']
        if 'discount_value' in data:
            coupon.discount_value = data['discount_value']
        if 'min_order_value' in data:
            coupon.min_order_value = data['min_order_value']
        if 'max_discount' in data:
            coupon.max_discount = data['max_discount']
        if 'usage_limit' in data:
            coupon.usage_limit = data['usage_limit']
        if 'is_one_time_per_user' in data:
            coupon.is_one_time_per_user = data['is_one_time_per_user']
        if 'start_at' in data:
            coupon.start_at = data['start_at']
        if 'end_at' in data:
            coupon.end_at = data['end_at']
        if 'is_active' in data:
            coupon.is_active = data['is_active']
        
        try:
            db.session.commit()
            return {'success': True, 'coupon': coupon.to_dict()}
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}
    
    @staticmethod
    def toggle_coupon(coupon_id):

        coupon = Coupon.query.get(coupon_id)

        if not coupon:

            return {
                'success': False,
                'message': 'Không tìm thấy coupon'
            }

        now = datetime.now()

        # =========================
        # KHÔNG CHO PHÉP THAO TÁC
        # NẾU ĐÃ HẾT HẠN
        # =========================

        if coupon.end_at and now > coupon.end_at:

            return {
                'success': False,
                'message': 'Coupon đã hết hạn, không thể thay đổi trạng thái'
            }

        # =========================
        # TOGGLE
        # =========================

        coupon.is_active = not coupon.is_active

        try:

            db.session.commit()

            return {

                'success': True,

                'message':
                    'Đã kích hoạt coupon'
                    if coupon.is_active
                    else 'Đã vô hiệu hóa coupon',

                'coupon': coupon.to_dict()
            }

        except Exception as e:

            db.session.rollback()

            return {
                'success': False,
                'message': str(e)
            }
    
    @staticmethod
    def validate_coupon(code, user_id, order_total):
        """Kiểm tra coupon có hợp lệ không"""
        now = datetime.now()
        coupon = Coupon.query.filter_by(code=code.upper(), is_active=True).first()
        
        if not coupon:
            return {'is_valid': False, 'discount_amount': 0, 'message': 'Mã không hợp lệ'}
        
        if coupon.start_at and now < coupon.start_at:
            return {'is_valid': False, 'discount_amount': 0, 'message': 'Mã chưa có hiệu lực'}
        
        if coupon.end_at and now > coupon.end_at:
            return {'is_valid': False, 'discount_amount': 0, 'message': 'Mã đã hết hạn'}
        
        if coupon.usage_limit and coupon.used_count >= coupon.usage_limit:
            return {'is_valid': False, 'discount_amount': 0, 'message': 'Mã đã hết lượt dùng'}
        # =====================================
        # ONE TIME PER USER
        # =====================================

        if coupon.is_one_time_per_user:

            existing_order = Order.query.filter_by(

                user_id=user_id,

                applied_coupon_id=coupon.id

            ).first()

            if existing_order:

                return {
                    'is_valid': False,
                    'discount_amount': 0,
                    'message': 'Bạn đã sử dụng mã này rồi'
                }
        
        if coupon.min_order_value and order_total < float(coupon.min_order_value):
            return {'is_valid': False, 'discount_amount': 0, 'message': f'Đơn tối thiểu {coupon.min_order_value:,.0f}đ'}
        
        # Tính tiền giảm
        if coupon.discount_type == 'percent':
            discount = order_total * float(coupon.discount_value) / 100
            if coupon.max_discount:
                discount = min(discount, float(coupon.max_discount))
        else:
            discount = min(float(coupon.discount_value), order_total)
        
        return {
            'is_valid': True,
            'discount_amount': round(discount, 2),
            'message': 'Áp dụng thành công',
            'coupon': coupon.to_dict()
        }
    
    @staticmethod
    def increment_used_count(coupon_id):
        """Tăng số lần sử dụng"""
        coupon = Coupon.query.get(coupon_id)
        if coupon:
            coupon.used_count = (coupon.used_count or 0) + 1
            db.session.commit()