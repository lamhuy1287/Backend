from extensions import db
from sqlalchemy import func, desc
from models.user import User
from models.order import Order
from utils.response import success, error


class UserService:

    # =====================================
    # UPDATE PROFILE (GIỮ NGUYÊN)
    # =====================================

    @staticmethod
    def update_profile(user_id, data):

        user = User.query.get(user_id)

        if not user:

            return error(
                "User not found"
            )

        name = data.get("name")
        phone = data.get("phone")
        address = data.get("address")

        user.name = name
        user.phone = phone
        user.address = address

        db.session.commit()

        return success(
            "Update profile success",
            {
                "user": {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "phone": user.phone,
                    "address": user.address,
                    "role": user.role
                }
            }
        )

    # =====================================
    # LẤY DANH SÁCH USER KÈM THỐNG KÊ ĐƠN HÀNG
    # =====================================

    @staticmethod
    def get_all_users_with_stats(page=1, limit=10, sort_by="successful_orders", sort_order="desc"):
        """
        Lấy danh sách users kèm số đơn hàng thành công
        - sort_by: successful_orders, name, email, total_spent
        - sort_order: asc, desc
        """
        try:
            # Trạng thái đơn hàng thành công
            successful_statuses = ['completed']
            
            # Subquery tính số đơn thành công và tổng chi tiêu
            order_stats_subq = (
                db.session.query(
                    Order.user_id,
                    func.count(Order.id).label('successful_orders'),
                    func.coalesce(func.sum(Order.total_price), 0).label('total_spent')
                )
                .filter(Order.status.in_(successful_statuses))
                .filter(Order.user_id.isnot(None))
                .group_by(Order.user_id)
                .subquery()
            )
            
            # Query chính
            query = (
                db.session.query(
                    User.id,
                    User.name,
                    User.email,
                    User.phone,
                    User.address,
                    User.created_at,
                    func.coalesce(order_stats_subq.c.successful_orders, 0).label('successful_orders'),
                    func.coalesce(order_stats_subq.c.total_spent, 0).label('total_spent')
                )
                .outerjoin(order_stats_subq, User.id == order_stats_subq.c.user_id)
                .filter(User.deleted_at.is_(None))
                .filter(User.role == 'user')
            )
            
            # Sắp xếp
            if sort_by == 'successful_orders':
                order_col = func.coalesce(order_stats_subq.c.successful_orders, 0)
            elif sort_by == 'total_spent':
                order_col = func.coalesce(order_stats_subq.c.total_spent, 0)
            elif sort_by == 'name':
                order_col = User.name
            elif sort_by == 'email':
                order_col = User.email
            else:
                order_col = func.coalesce(order_stats_subq.c.successful_orders, 0)
            
            if sort_order == 'desc':
                query = query.order_by(desc(order_col))
            else:
                query = query.order_by(order_col)
            
            # Phân trang
            paginated = query.paginate(page=page, per_page=limit, error_out=False)
            
            items = paginated.items
            total = paginated.total
            
            data = []
            for item in items:
                data.append({
                    'id': item.id,
                    'name': item.name,
                    'email': item.email,
                    'phone': item.phone or '',
                    'address': item.address or '',
                    'created_at': item.created_at.isoformat() if item.created_at else None,
                    'successful_orders': int(item.successful_orders),
                    'total_spent': float(item.total_spent)
                })
            
            return success(
                "Lấy danh sách người dùng thành công",
                {
                    'items': data,
                    'total': total,
                    'page': page,
                    'limit': limit,
                    'pages': (total + limit - 1) // limit if total > 0 else 1
                }
            )
            
        except Exception as e:
            return error(f"Lỗi khi lấy danh sách người dùng: {str(e)}")

    # =====================================
    # LẤY CHI TIẾT USER + LỊCH SỬ ĐƠN HÀNG
    # =====================================

    @staticmethod
    def get_user_detail(user_id):
        """Lấy chi tiết user và lịch sử mua hàng"""
        try:
            user = User.query.filter(
                User.id == user_id,
                User.deleted_at.is_(None)
            ).first()
            
            if not user:
                return error("Không tìm thấy người dùng")
            
            # Lấy danh sách đơn hàng
            orders = Order.query.filter_by(
                user_id=user_id
            ).order_by(Order.created_at.desc()).all()
            
            orders_data = []
            for order in orders:
                orders_data.append({
                    'id': order.id,
                    'customer_name': order.customer_name,
                    'total_price': float(order.total_price) if order.total_price else 0,
                    'status': order.status,
                    'payment_method': order.payment_method,
                    'payment_status': order.payment_status,
                    'created_at': order.created_at.isoformat() if order.created_at else None
                })
            
            # Đếm số đơn thành công
            successful_statuses = ['completed']
            successful_count = len([
                o for o in orders_data 
                if o['status'] in successful_statuses
            ])
            
            data = {
                'id': user.id,
                'name': user.name,
                'email': user.email,
                'phone': user.phone or '',
                'address': user.address or '',
                'created_at': user.created_at.isoformat() if user.created_at else None,
                'orders': orders_data,
                'total_orders': len(orders_data),
                'successful_orders': successful_count
            }
            
            return success("Lấy chi tiết người dùng thành công", data)
            
        except Exception as e:
            return error(f"Lỗi khi lấy chi tiết người dùng: {str(e)}")

    # =====================================
    # SỬA LẠI: TÌM KIẾM USER KÈM THỐNG KÊ
    # =====================================

    @staticmethod
    def search_users(keyword, page=1, limit=10):
        """Tìm kiếm user theo tên, email hoặc số điện thoại - Có kèm thống kê"""
        try:
            # Trạng thái đơn hàng thành công
            successful_statuses = ['completed']
            
            # Subquery tính số đơn thành công và tổng chi tiêu
            order_stats_subq = (
                db.session.query(
                    Order.user_id,
                    func.count(Order.id).label('successful_orders'),
                    func.coalesce(func.sum(Order.total_price), 0).label('total_spent')
                )
                .filter(Order.status.in_(successful_statuses))
                .filter(Order.user_id.isnot(None))
                .group_by(Order.user_id)
                .subquery()
            )
            
            # Query chính với tìm kiếm
            query = (
                db.session.query(
                    User.id,
                    User.name,
                    User.email,
                    User.phone,
                    User.address,
                    User.created_at,
                    func.coalesce(order_stats_subq.c.successful_orders, 0).label('successful_orders'),
                    func.coalesce(order_stats_subq.c.total_spent, 0).label('total_spent')
                )
                .outerjoin(order_stats_subq, User.id == order_stats_subq.c.user_id)
                .filter(User.deleted_at.is_(None))
                .filter(User.role == 'user')
                .filter(
                    db.or_(
                        User.name.ilike(f'%{keyword}%'),
                        User.email.ilike(f'%{keyword}%'),
                        User.phone.ilike(f'%{keyword}%')
                    )
                )
            )
            
            # Mặc định sắp xếp theo tên
            query = query.order_by(User.name)
            
            # Phân trang
            paginated = query.paginate(page=page, per_page=limit, error_out=False)
            
            data = []
            for item in paginated.items:
                data.append({
                    'id': item.id,
                    'name': item.name,
                    'email': item.email,
                    'phone': item.phone or '',
                    'address': item.address or '',
                    'created_at': item.created_at.isoformat() if item.created_at else None,
                    'successful_orders': int(item.successful_orders),
                    'total_spent': float(item.total_spent)
                })
            
            return success(
                "Kết quả tìm kiếm",
                {
                    'items': data,
                    'total': paginated.total,
                    'page': page,
                    'limit': limit,
                    'pages': (paginated.total + limit - 1) // limit if paginated.total > 0 else 1
                }
            )
            
        except Exception as e:
            return error(f"Lỗi khi tìm kiếm: {str(e)}")