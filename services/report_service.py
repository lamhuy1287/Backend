# services/report_service.py - FULL VERSION

from datetime import datetime, timedelta
from sqlalchemy import func, extract, and_, text
from extensions import db
from models.order import Order, OrderItem
from models.product import Product, ProductVariant
from models.category import Category
from models.user import User
from utils.response import success, error


class ReportService:

    @staticmethod
    def get_revenue_report(start_date, end_date, compare_mode="previous_period"):
        """
        BÁO CÁO DOANH THU
        """
        # Parse dates
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
        
        # =====================================
        # 1. TỔNG DOANH THU
        # =====================================
        total_revenue = db.session.query(
            func.coalesce(func.sum(Order.total_price), 0)
        ).filter(
            Order.status == 'completed',
            Order.created_at >= start,
            Order.created_at <= end
        ).scalar() or 0
        
        # =====================================
        # 2. TỔNG SỐ ĐƠN HÀNG
        # =====================================
        total_orders = db.session.query(
            func.count(Order.id)
        ).filter(
            Order.status == 'completed',
            Order.created_at >= start,
            Order.created_at <= end
        ).scalar() or 0
        
        # =====================================
        # 3. TỔNG SỐ SẢN PHẨM ĐÃ BÁN
        # =====================================
        total_products_sold = db.session.query(
            func.coalesce(func.sum(OrderItem.quantity), 0)
        ).join(
            Order, Order.id == OrderItem.order_id
        ).filter(
            Order.status == 'completed',
            Order.created_at >= start,
            Order.created_at <= end
        ).scalar() or 0
        
        # =====================================
        # 4. GIÁ TRỊ ĐƠN HÀNG TRUNG BÌNH
        # =====================================
        avg_order_value = 0
        if total_orders > 0:
            avg_order_value = float(total_revenue) / total_orders
        
        # =====================================
        # 5. DOANH THU THEO NGÀY
        # =====================================
        daily_rows = db.session.query(
            func.date(Order.created_at).label('date'),
            func.coalesce(func.sum(Order.total_price), 0).label('revenue')
        ).filter(
            Order.status == 'completed',
            Order.created_at >= start,
            Order.created_at <= end
        ).group_by(func.date(Order.created_at)).all()
        
        daily_map = {row.date: float(row.revenue) for row in daily_rows}
        
        daily_revenue = []
        current = start
        while current < end:
            date_str = current.strftime('%d/%m')
            revenue = daily_map.get(current.date(), 0)
            daily_revenue.append({
                'date': date_str,
                'revenue': revenue
            })
            current += timedelta(days=1)
        
        # =====================================
        # 6. DOANH THU THEO DANH MỤC
        # =====================================
        category_rows = db.session.query(
            Category.name.label('category_name'),
            func.coalesce(func.sum(OrderItem.price * OrderItem.quantity), 0).label('revenue')
        ).join(
            ProductVariant, ProductVariant.id == OrderItem.product_variant_id
        ).join(
            Product, Product.id == ProductVariant.product_id
        ).join(
            Category, Category.id == Product.category_id
        ).join(
            Order, Order.id == OrderItem.order_id
        ).filter(
            Order.status == 'completed',
            Order.created_at >= start,
            Order.created_at <= end
        ).group_by(Category.name).all()
        
        total_revenue_category = sum(float(row.revenue) for row in category_rows)
        
        revenue_by_category = []
        for row in category_rows:
            revenue = float(row.revenue)
            percent = 0
            if total_revenue_category > 0:
                percent = round((revenue / total_revenue_category) * 100, 2)
            revenue_by_category.append({
                'category_name': row.category_name or 'Khác',
                'revenue': revenue,
                'percent': percent
            })
        
        # =====================================
        # 7. DOANH THU THEO PHƯƠNG THỨC THANH TOÁN
        # =====================================
        payment_rows = db.session.query(
            Order.payment_method,
            func.coalesce(func.sum(Order.total_price), 0).label('revenue')
        ).filter(
            Order.status == 'completed',
            Order.created_at >= start,
            Order.created_at <= end
        ).group_by(Order.payment_method).all()
        
        total_revenue_payment = sum(float(row.revenue) for row in payment_rows)
        
        payment_method_map = {
            'cod': 'COD',
            'vnpay': 'VNPay',
            'momo': 'MoMo',
            'bank_transfer': 'Chuyển khoản'
        }
        
        revenue_by_payment = []
        for row in payment_rows:
            revenue = float(row.revenue)
            percent = 0
            if total_revenue_payment > 0:
                percent = round((revenue / total_revenue_payment) * 100, 2)
            revenue_by_payment.append({
                'payment_method': payment_method_map.get(row.payment_method, row.payment_method),
                'revenue': revenue,
                'percent': percent
            })
        
        # =====================================
        # 8. SO SÁNH TĂNG TRƯỞNG
        # =====================================
        days_diff = (end - start).days
        
        if compare_mode == "previous_period":
            previous_start = start - timedelta(days=days_diff)
            previous_end = start
        else:
            previous_start = start.replace(year=start.year - 1)
            previous_end = end.replace(year=end.year - 1)
        
        previous_total = db.session.query(
            func.coalesce(func.sum(Order.total_price), 0)
        ).filter(
            Order.status == 'completed',
            Order.created_at >= previous_start,
            Order.created_at < previous_end
        ).scalar() or 0
        
        growth_percent = 0
        revenue_change = float(total_revenue) - float(previous_total)
        
        if previous_total and float(previous_total) > 0:
            growth_percent = round((revenue_change / float(previous_total)) * 100, 2)
        
        result = {
            'summary': {
                'total_revenue': round(float(total_revenue), 2),
                'total_orders': int(total_orders),
                'total_products_sold': int(total_products_sold),
                'avg_order_value': round(avg_order_value, 2)
            },
            'daily_revenue': daily_revenue,
            'revenue_by_category': revenue_by_category,
            'revenue_by_payment': revenue_by_payment,
            'comparison': {
                'previous_total': round(float(previous_total), 2),
                'current_total': round(float(total_revenue), 2),
                'revenue_change': round(revenue_change, 2),
                'growth_percent': growth_percent
            }
        }
        
        return result


# services/report_service.py - Sửa phần get_order_report

    @staticmethod
    def get_order_report(start_date, end_date):
        """
        BÁO CÁO ĐƠN HÀNG
        """
        
        # Parse dates
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
        
        # =====================================
        # 1. TỔNG SỐ ĐƠN HÀNG (tất cả status)
        # =====================================
        total_orders = db.session.query(
            func.count(Order.id)
        ).filter(
            Order.created_at >= start,
            Order.created_at <= end
        ).scalar() or 0
        
        # =====================================
        # 2. ĐƠN HÀNG THEO TRẠNG THÁI
        # =====================================
        status_rows = db.session.query(
            Order.status,
            func.count(Order.id).label('count'),
            func.coalesce(func.sum(Order.total_price), 0).label('revenue')
        ).filter(
            Order.created_at >= start,
            Order.created_at <= end
        ).group_by(Order.status).all()
        
        total_count = sum(row.count for row in status_rows)
        
        orders_by_status = []
        for row in status_rows:
            percent = 0
            if total_count > 0:
                percent = round((row.count / total_count) * 100, 2)
            orders_by_status.append({
                'status': row.status,
                'count': row.count,
                'percent': percent,
                'revenue': float(row.revenue)
            })
        
        # =====================================
        # 2b. Lấy số lượng theo từng trạng thái
        # =====================================
        pending_orders = next((item['count'] for item in orders_by_status if item['status'] == 'pending'), 0)
        confirmed_orders = next((item['count'] for item in orders_by_status if item['status'] == 'confirmed'), 0)
        shipping_orders = next((item['count'] for item in orders_by_status if item['status'] == 'shipping'), 0)
        completed_orders = next((item['count'] for item in orders_by_status if item['status'] == 'completed'), 0)
        cancelled_orders = next((item['count'] for item in orders_by_status if item['status'] == 'cancelled'), 0)
        returned_orders = next((item['count'] for item in orders_by_status if item['status'] == 'return_requested'), 0)
        
        # =====================================
        # 3. TỶ LỆ THEO TỪNG GIAI ĐOẠN
        # =====================================
        # Tỷ lệ xác nhận = confirmed / total_orders * 100
        confirmation_rate = 0
        if total_orders > 0:
            confirmation_rate = round((confirmed_orders / total_orders) * 100, 2)
        
        # Tỷ lệ giao hàng = shipping / confirmed * 100
        shipping_rate = 0
        if confirmed_orders > 0:
            shipping_rate = round((shipping_orders / confirmed_orders) * 100, 2)
        
        # Tỷ lệ thành công = completed / shipping * 100
        success_rate = 0
        if shipping_orders > 0:
            success_rate = round((completed_orders / shipping_orders) * 100, 2)
        
        # =====================================
        # 4. ĐƠN HÀNG THEO NGÀY
        # =====================================
        daily_rows = db.session.query(
            func.date(Order.created_at).label('date'),
            func.count(Order.id).label('count')
        ).filter(
            Order.created_at >= start,
            Order.created_at <= end
        ).group_by(func.date(Order.created_at)).all()
        
        daily_map = {row.date: row.count for row in daily_rows}
        
        orders_by_date = []
        current = start
        while current < end:
            date_str = current.strftime('%d/%m')
            count = daily_map.get(current.date(), 0)
            orders_by_date.append({
                'date': date_str,
                'count': count
            })
            current += timedelta(days=1)
        
        # =====================================
        # 5. GIÁ TRỊ ĐƠN HÀNG TRUNG BÌNH
        # =====================================
        avg_order_value = db.session.query(
            func.avg(Order.total_price)
        ).filter(
            Order.status == 'completed',
            Order.created_at >= start,
            Order.created_at <= end
        ).scalar() or 0
        
        # =====================================
        # 6. THỜI GIAN XÁC NHẬN TRUNG BÌNH (giờ)
        # =====================================
        from sqlalchemy import text
        
        confirmation_time = db.session.query(
            func.avg(
                func.timestampdiff(text('HOUR'), Order.created_at, Order.updated_at)
            )
        ).filter(
            Order.status.in_(['confirmed', 'shipping', 'completed']),
            Order.created_at >= start,
            Order.created_at <= end
        ).scalar() or 0
        
        if confirmation_time:
            confirmation_time = round(float(confirmation_time), 2)
        else:
            confirmation_time = 0
        
        # =====================================
        # 7. TRẢ VỀ KẾT QUẢ
        # =====================================
        result = {
            'orders_by_status': orders_by_status,
            'orders_by_date': orders_by_date,
            'total_orders': total_orders,
            'average_order_value': round(float(avg_order_value), 2),
            'processing_time': {
                'avg_confirmation_hours': confirmation_time
            },
            # Các tỷ lệ chi tiết
            'rates': {
                'confirmation_rate': confirmation_rate,    # Tỷ lệ đã xác nhận
                'shipping_rate': shipping_rate,            # Tỷ lệ đang giao
                'success_rate': success_rate               # Tỷ lệ thành công
            },
            # Tổng hợp số lượng
            'summary': {
                'pending': pending_orders,
                'confirmed': confirmed_orders,
                'shipping': shipping_orders,
                'completed': completed_orders,
                'cancelled': cancelled_orders,
                'returned': returned_orders
            }
        }
        
        return result
    # services/report_service.py - THÊM METHOD NÀY

# =====================================
# BÁO CÁO KHÁCH HÀNG
# =====================================
    @staticmethod
    def get_customer_report(start_date, end_date):
        """
        BÁO CÁO KHÁCH HÀNG
        
        Args:
            start_date: string (YYYY-MM-DD)
            end_date: string (YYYY-MM-DD)
        
        Returns:
            dict: Dữ liệu báo cáo khách hàng
        """
        
        # Parse dates
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
        
        from models.user import User
        
        # =====================================
        # 1. KHÁCH HÀNG MỚI THEO NGÀY
        # =====================================
        new_customer_rows = db.session.query(
            func.date(User.created_at).label('date'),
            func.count(User.id).label('count')
        ).filter(
            User.created_at >= start,
            User.created_at <= end,
            User.deleted_at.is_(None),
            User.role == 'user'
        ).group_by(func.date(User.created_at)).all()
        
        daily_map = {row.date: row.count for row in new_customer_rows}
        
        new_customers_by_date = []
        current = start
        while current < end:
            date_str = current.strftime('%d/%m')
            count = daily_map.get(current.date(), 0)
            new_customers_by_date.append({
                'date': date_str,
                'count': count
            })
            current += timedelta(days=1)
        
        # =====================================
        # 2. TỔNG SỐ KHÁCH HÀNG
        # =====================================
        total_customers = User.query.filter(
            User.deleted_at.is_(None),
            User.role == 'user'
        ).count()
        
        # =====================================
        # 3. KHÁCH HÀNG MỚI TRONG KỲ
        # =====================================
        new_customers = User.query.filter(
            User.created_at >= start,
            User.created_at <= end,
            User.deleted_at.is_(None),
            User.role == 'user'
        ).count()
        
        # =====================================
        # 4. KHÁCH HÀNG QUAY LẠI
        # =====================================
        # Khách hàng có đơn hàng trong kỳ và đã có đơn hàng trước kỳ
        returning_customers = db.session.query(
            func.count(func.distinct(Order.user_id))
        ).filter(
            Order.status == 'completed',
            Order.created_at >= start,
            Order.created_at <= end,
            Order.user_id.in_(
                db.session.query(Order.user_id).filter(
                    Order.created_at < start,
                    Order.status == 'completed'
                )
            )
        ).scalar() or 0
        
        # =====================================
        # 5. TỶ LỆ GIỮ CHÂN KHÁCH HÀNG
        # =====================================
        retention_rate = 0
        if new_customers > 0:
            retention_rate = round((returning_customers / new_customers) * 100, 2)
        
        # =====================================
        # 6. PHÂN KHÚC KHÁCH HÀNG THEO CHI TIÊU
        # =====================================
        customer_spending = db.session.query(
            User.id,
            func.coalesce(func.sum(Order.total_price), 0).label('total_spent'),
            func.count(Order.id).label('order_count')
        ).outerjoin(
            Order, and_(
                Order.user_id == User.id,
                Order.status == 'completed'
            )
        ).filter(
            User.deleted_at.is_(None),
            User.role == 'user'
        ).group_by(User.id).all()
        
        segments = {
            'vip': {'name': 'VIP (>10tr)', 'count': 0, 'min_spent': 10000000},
            'regular': {'name': 'Thường (1-10tr)', 'count': 0, 'min_spent': 1000000},
            'new': {'name': 'Mới (<1tr)', 'count': 0}
        }
        
        total_spent_all = 0
        for customer in customer_spending:
            spent = float(customer.total_spent)
            total_spent_all += spent
            if spent >= segments['vip']['min_spent']:
                segments['vip']['count'] += 1
            elif spent >= segments['regular']['min_spent']:
                segments['regular']['count'] += 1
            else:
                segments['new']['count'] += 1
        
        total_segmented = sum(seg['count'] for seg in segments.values())
        
        customer_segments = []
        for key, seg in segments.items():
            percent = 0
            if total_segmented > 0:
                percent = round((seg['count'] / total_segmented) * 100, 2)
            customer_segments.append({
                'segment': key,
                'name': seg['name'],
                'count': seg['count'],
                'percent': percent
            })
        
        # =====================================
        # 7. TOP KHÁCH HÀNG
        # =====================================
        top_customers = db.session.query(
            User.id,
            User.name,
            User.email,
            func.count(Order.id).label('order_count'),
            func.coalesce(func.sum(Order.total_price), 0).label('total_spent')
        ).join(
            Order, Order.user_id == User.id
        ).filter(
            Order.status == 'completed',
            Order.created_at >= start,
            Order.created_at <= end,
            User.deleted_at.is_(None),
            User.role == 'user'
        ).group_by(User.id).order_by(
            func.sum(Order.total_price).desc()
        ).limit(10).all()
        
        top_customers_data = []
        for row in top_customers:
            top_customers_data.append({
                'name': row.name,
                'email': row.email,
                'order_count': row.order_count,
                'total_spent': float(row.total_spent)
            })
        
        # =====================================
        # 8. CÁC CHỈ SỐ KHÁC
        # =====================================
        # Tổng số đơn hàng thành công trong kỳ
        total_orders_in_period = db.session.query(func.count(Order.id)).filter(
            Order.status == 'completed',
            Order.created_at >= start,
            Order.created_at <= end
        ).scalar() or 0
        
        # Số đơn trung bình mỗi khách
        avg_orders_per_customer = 0
        if total_customers > 0:
            avg_orders_per_customer = round(total_orders_in_period / total_customers, 2)
        
        # Giá trị vòng đời khách hàng (CLV)
        total_revenue_in_period = db.session.query(
            func.coalesce(func.sum(Order.total_price), 0)
        ).filter(
            Order.status == 'completed',
            Order.created_at >= start,
            Order.created_at <= end
        ).scalar() or 0
        
        customer_lifetime_value = 0
        if total_customers > 0:
            customer_lifetime_value = round(float(total_revenue_in_period) / total_customers, 2)
        
        # =====================================
        # 9. TRẢ VỀ KẾT QUẢ
        # =====================================
        result = {
            'new_customers_by_date': new_customers_by_date,
            'top_customers': top_customers_data,
            'customer_segments': customer_segments,
            'total_customers': total_customers,
            'new_customers': new_customers,
            'returning_customers': returning_customers,
            'retention_rate': retention_rate,
            'avg_orders_per_customer': avg_orders_per_customer,
            'customer_lifetime_value': customer_lifetime_value
        }
        
        return result
# services/report_service.py - SỬA LẠI METHOD get_product_report

# =====================================
# BÁO CÁO SẢN PHẨM
# =====================================
    @staticmethod
    def get_product_report(start_date, end_date, product_id=None):
        """
        BÁO CÁO SẢN PHẨM
        
        Args:
            start_date: string (YYYY-MM-DD)
            end_date: string (YYYY-MM-DD)
            product_id: int (optional) - Lọc theo sản phẩm cụ thể
        
        Returns:
            dict: Dữ liệu báo cáo sản phẩm
        """
        
        from models.product import Product, ProductVariant
        from models.category import Category
        from models.order import Order, OrderItem
        
        try:
            # Parse dates
            start = datetime.strptime(start_date, '%Y-%m-%d')
            end = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
            
            # =====================================
            # 1. TỔNG QUAN
            # =====================================
            
            # Tổng số lượng sản phẩm đã bán
            total_sold = db.session.query(
                func.coalesce(func.sum(OrderItem.quantity), 0)
            ).join(
                Order, Order.id == OrderItem.order_id
            ).filter(
                Order.status == 'completed',
                Order.created_at >= start,
                Order.created_at <= end
            ).scalar()
            
            if total_sold is None:
                total_sold = 0
            else:
                total_sold = int(total_sold)
            
            # Tổng doanh thu từ sản phẩm
            total_revenue = db.session.query(
                func.coalesce(func.sum(OrderItem.price * OrderItem.quantity), 0)
            ).join(
                Order, Order.id == OrderItem.order_id
            ).filter(
                Order.status == 'completed',
                Order.created_at >= start,
                Order.created_at <= end
            ).scalar()
            
            if total_revenue is None:
                total_revenue = 0
            else:
                total_revenue = float(total_revenue)
            
            # Số sản phẩm khác nhau đã bán (unique SKU)
            unique_products = db.session.query(
                func.count(func.distinct(ProductVariant.product_id))
            ).join(
                OrderItem, OrderItem.product_variant_id == ProductVariant.id
            ).join(
                Order, Order.id == OrderItem.order_id
            ).filter(
                Order.status == 'completed',
                Order.created_at >= start,
                Order.created_at <= end
            ).scalar()
            
            if unique_products is None:
                unique_products = 0
            else:
                unique_products = int(unique_products)
            
            # Giá bán trung bình
            avg_price = 0
            if total_sold > 0:
                avg_price = round(total_revenue / total_sold, 2)
            
            # =====================================
            # 2. TOP SẢN PHẨM BÁN CHẠY
            # =====================================
            top_products_data = []
            
            try:
                top_products_query = db.session.query(
                    Product.id,
                    Product.name,
                    func.coalesce(func.sum(OrderItem.quantity), 0).label('sold'),
                    func.coalesce(func.sum(OrderItem.price * OrderItem.quantity), 0).label('revenue')
                ).join(
                    ProductVariant, ProductVariant.product_id == Product.id
                ).join(
                    OrderItem, OrderItem.product_variant_id == ProductVariant.id
                ).join(
                    Order, Order.id == OrderItem.order_id
                ).filter(
                    Order.status == 'completed',
                    Order.created_at >= start,
                    Order.created_at <= end,
                    Product.deleted_at.is_(None)
                ).group_by(Product.id).order_by(
                    func.coalesce(func.sum(OrderItem.quantity), 0).desc()
                ).limit(10)
                
                if product_id:
                    top_products_query = top_products_query.filter(Product.id == product_id)
                
                top_products = top_products_query.all()
                
                # Tính tổng doanh thu để tính phần trăm đóng góp
                total_revenue_all = 0
                for row in top_products:
                    revenue_val = float(row.revenue) if row.revenue else 0
                    total_revenue_all += revenue_val
                
                for row in top_products:
                    sold_val = int(row.sold) if row.sold else 0
                    revenue_val = float(row.revenue) if row.revenue else 0
                    contribution = 0
                    if total_revenue_all > 0:
                        contribution = round((revenue_val / total_revenue_all) * 100, 2)
                    top_products_data.append({
                        'id': row.id,
                        'name': row.name,
                        'sold': sold_val,
                        'revenue': round(revenue_val, 2),
                        'contribution': contribution
                    })
            except Exception as e:
                print(f"Error in top_products: {str(e)}")
                top_products_data = []
            
            # =====================================
            # 3. SẢN PHẨM BÁN CHẬM
            # =====================================
            low_products_data = []
            if not product_id:
                try:
                    low_products = db.session.query(
                        Product.id,
                        Product.name,
                        func.coalesce(func.sum(OrderItem.quantity), 0).label('sold'),
                        func.coalesce(func.sum(OrderItem.price * OrderItem.quantity), 0).label('revenue')
                    ).outerjoin(
                        ProductVariant, ProductVariant.product_id == Product.id
                    ).outerjoin(
                        OrderItem, OrderItem.product_variant_id == ProductVariant.id
                    ).outerjoin(
                        Order, and_(
                            Order.id == OrderItem.order_id,
                            Order.status == 'completed',
                            Order.created_at >= start,
                            Order.created_at <= end
                        )
                    ).filter(
                        Product.deleted_at.is_(None)
                    ).group_by(Product.id).order_by(
                        func.coalesce(func.sum(OrderItem.quantity), 0).asc()
                    ).limit(10).all()
                    
                    for row in low_products:
                        sold_val = int(row.sold) if row.sold else 0
                        revenue_val = float(row.revenue) if row.revenue else 0
                        low_products_data.append({
                            'id': row.id,
                            'name': row.name,
                            'sold': sold_val,
                            'revenue': round(revenue_val, 2)
                        })
                except Exception as e:
                    print(f"Error in low_products: {str(e)}")
                    low_products_data = []
            
            # =====================================
            # 4. PHÂN BỐ THEO DANH MỤC
            # =====================================
            category_data = []
            try:
                category_sales = db.session.query(
                    Category.name.label('category_name'),
                    func.coalesce(func.sum(OrderItem.quantity), 0).label('sold')
                ).join(
                    Product, Product.category_id == Category.id
                ).join(
                    ProductVariant, ProductVariant.product_id == Product.id
                ).join(
                    OrderItem, OrderItem.product_variant_id == ProductVariant.id
                ).join(
                    Order, Order.id == OrderItem.order_id
                ).filter(
                    Order.status == 'completed',
                    Order.created_at >= start,
                    Order.created_at <= end,
                    Product.deleted_at.is_(None),
                    Category.name.isnot(None)
                ).group_by(Category.name).all()
                
                total_sold_category = 0
                for row in category_sales:
                    sold_val = int(row.sold) if row.sold else 0
                    total_sold_category += sold_val
                
                for row in category_sales:
                    sold_val = int(row.sold) if row.sold else 0
                    percent = 0
                    if total_sold_category > 0:
                        percent = round((sold_val / total_sold_category) * 100, 2)
                    category_data.append({
                        'category_name': row.category_name,
                        'sold': sold_val,
                        'percent': percent
                    })
            except Exception as e:
                print(f"Error in category_sales: {str(e)}")
                category_data = []
            
            # =====================================
            # 5. CHI TIẾT BIẾN THỂ (nếu có product_id)
            # =====================================
            variant_data = []
            selected_product_info = None
            
            if product_id:
                try:
                    # Thông tin sản phẩm được chọn
                    product = Product.query.filter(
                        Product.id == product_id,
                        Product.deleted_at.is_(None)
                    ).first()
                    
                    if product:
                        selected_product_info = {
                            'id': product.id,
                            'name': product.name
                        }
                    
                    # Chi tiết biến thể
                    variants = db.session.query(
                        ProductVariant.id,
                        ProductVariant.variant_name,
                        ProductVariant.sku,
                        ProductVariant.quantity.label('stock'),
                        func.coalesce(func.sum(OrderItem.quantity), 0).label('sold'),
                        func.coalesce(func.sum(OrderItem.price * OrderItem.quantity), 0).label('revenue')
                    ).outerjoin(
                        OrderItem, OrderItem.product_variant_id == ProductVariant.id
                    ).outerjoin(
                        Order, and_(
                            Order.id == OrderItem.order_id,
                            Order.status == 'completed',
                            Order.created_at >= start,
                            Order.created_at <= end
                        )
                    ).filter(
                        ProductVariant.product_id == product_id,
                        ProductVariant.deleted_at.is_(None)
                    ).group_by(ProductVariant.id).all()
                    
                    total_sold_variants = 0
                    for row in variants:
                        sold_val = int(row.sold) if row.sold else 0
                        total_sold_variants += sold_val
                    
                    for row in variants:
                        sold_val = int(row.sold) if row.sold else 0
                        revenue_val = float(row.revenue) if row.revenue else 0
                        stock_val = int(row.stock) if row.stock else 0
                        percent = 0
                        if total_sold_variants > 0:
                            percent = round((sold_val / total_sold_variants) * 100, 2)
                        variant_data.append({
                            'id': row.id,
                            'variant_name': row.variant_name or 'Mặc định',
                            'sku': row.sku or '-',
                            'stock': stock_val,
                            'sold': sold_val,
                            'revenue': round(revenue_val, 2),
                            'percent': percent
                        })
                except Exception as e:
                    print(f"Error in variants: {str(e)}")
                    variant_data = []
            
            # =====================================
            # 6. TRẢ VỀ KẾT QUẢ
            # =====================================
            result = {
                'summary': {
                    'total_sold': int(total_sold),
                    'total_revenue': round(float(total_revenue), 2),
                    'unique_products': int(unique_products),
                    'avg_price': round(avg_price, 2)
                },
                'top_products': top_products_data,
                'low_products': low_products_data,
                'category_sales': category_data,
                'product_variants': variant_data,
                'selected_product_info': selected_product_info
            }
            
            return result
            
        except Exception as e:
            print(f"ERROR in get_product_report: {str(e)}")
            import traceback
            traceback.print_exc()
            # Trả về dữ liệu rỗng thay vì lỗi
            return {
                'summary': {
                    'total_sold': 0,
                    'total_revenue': 0,
                    'unique_products': 0,
                    'avg_price': 0
                },
                'top_products': [],
                'low_products': [],
                'category_sales': [],
                'product_variants': [],
                'selected_product_info': None
            }
    # services/report_service.py - Cập nhật method get_discount_report

    @staticmethod
    def get_discount_report(start_date, end_date):
        """
        BÁO CÁO GIẢM GIÁ SẢN PHẨM (DISCOUNT)
        
        Args:
            start_date: string (YYYY-MM-DD)
            end_date: string (YYYY-MM-DD)
        
        Returns:
            dict: Dữ liệu báo cáo giảm giá sản phẩm
        """
        
        from models.discount import Discount
        from models.product import Product, ProductVariant
        from models.order import Order, OrderItem
        from sqlalchemy import and_
        
        # Parse dates
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
        
        now = datetime.now()
        
        # =====================================
        # 1. TỔNG QUAN DISCOUNT
        # =====================================
        
        # Tổng số discount (tất cả)
        total_discounts = Discount.query.count()
        
        # Số discount đang active (theo thời gian)
        active_discounts = Discount.query.filter(
            Discount.is_active == True,
            db.or_(
                Discount.start_at.is_(None),
                Discount.start_at <= now
            ),
            db.or_(
                Discount.end_at.is_(None),
                Discount.end_at >= now
            )
        ).count()
        
        # Phân bố theo cấp độ
        variant_discounts = Discount.query.filter_by(discount_level='variant').count()
        product_discounts = Discount.query.filter_by(discount_level='product').count()
        category_discounts = Discount.query.filter_by(discount_level='category').count()
        
        discount_by_level = [
            {'level': 'variant', 'name': 'Biến thể', 'count': variant_discounts},
            {'level': 'product', 'name': 'Sản phẩm', 'count': product_discounts},
            {'level': 'category', 'name': 'Danh mục', 'count': category_discounts}
        ]
        
        # =====================================
        # 2. DANH SÁCH DISCOUNT ĐANG HIỆU LỰC (TOP ACTIVE)
        # =====================================
        active_discounts_list = Discount.query.filter(
            Discount.is_active == True,
            db.or_(
                Discount.start_at.is_(None),
                Discount.start_at <= now
            ),
            db.or_(
                Discount.end_at.is_(None),
                Discount.end_at >= now
            )
        ).order_by(Discount.priority.desc()).limit(10).all()
        
        top_active_discounts = []
        for d in active_discounts_list:
            item = {
                'id': d.id,
                'discount_level': d.discount_level,
                'discount_type': d.discount_type,
                'discount_value': float(d.discount_value),
                'priority': d.priority,
                'is_active': d.is_active,
                'start_at': d.start_at.isoformat() if d.start_at else None,
                'end_at': d.end_at.isoformat() if d.end_at else None
            }
            
            # Lấy tên đối tượng được áp dụng discount
            if d.discount_level == 'variant' and d.variant:
                product_name = d.variant.product.name if d.variant.product else ''
                variant_name = d.variant.variant_name or ''
                item['target_name'] = f"{product_name} - {variant_name}" if product_name else variant_name
            elif d.discount_level == 'product' and d.product:
                item['target_name'] = d.product.name
            elif d.discount_level == 'category' and d.category:
                item['target_name'] = d.category.name
            else:
                item['target_name'] = 'Không xác định'
            
            top_active_discounts.append(item)
        
        # =====================================
        # 3. HIỆU QUẢ GIẢM GIÁ TRONG KỲ
        # =====================================
        
        # Lấy tất cả order items có kèm discount (cần join với discount)
        order_items_with_discount = db.session.query(
            OrderItem.product_variant_id,
            OrderItem.quantity,
            OrderItem.price.label('sale_price'),
            ProductVariant.price.label('original_price'),
            Order.created_at
        ).join(
            ProductVariant, ProductVariant.id == OrderItem.product_variant_id
        ).join(
            Order, Order.id == OrderItem.order_id
        ).filter(
            Order.status == 'completed',
            Order.created_at >= start,
            Order.created_at <= end,
            OrderItem.price < ProductVariant.price  # Có giảm giá
        ).all()
        
        # Tính tổng tiền giảm
        total_discount_amount = 0
        total_revenue_from_discounted = 0
        discounted_products_map = {}
        
        for item in order_items_with_discount:
            discount_amt = (float(item.original_price) - float(item.sale_price)) * item.quantity
            revenue = float(item.sale_price) * item.quantity
            
            total_discount_amount += discount_amt
            total_revenue_from_discounted += revenue
            
            # Lấy product_id qua variant
            variant = ProductVariant.query.get(item.product_variant_id)
            if variant and variant.product_id not in discounted_products_map:
                discounted_products_map[variant.product_id] = {
                    'product_id': variant.product_id,
                    'sold': 0,
                    'revenue': 0,
                    'discount': 0
                }
            
            if variant:
                discounted_products_map[variant.product_id]['sold'] += item.quantity
                discounted_products_map[variant.product_id]['revenue'] += revenue
                discounted_products_map[variant.product_id]['discount'] += discount_amt
        
        # Số sản phẩm được giảm giá
        discounted_products_count = len(discounted_products_map)
        
        # =====================================
        # 4. SẢN PHẨM ĐƯỢC GIẢM GIÁ NHIỀU NHẤT (TOP 10)
        # =====================================
        discounted_products_list = []
        for pid, data in discounted_products_map.items():
            product = Product.query.get(pid)
            discounted_products_list.append({
                'product_id': pid,
                'product_name': product.name if product else f'ID:{pid}',
                'sold_with_discount': data['sold'],
                'revenue_with_discount': round(data['revenue'], 2),
                'total_discount': round(data['discount'], 2)
            })
        
        # Sắp xếp theo tổng tiền giảm giảm dần và lấy top 10
        discounted_products_list.sort(key=lambda x: x['total_discount'], reverse=True)
        top_discounted_products = discounted_products_list[:10]
        
        # =====================================
        # 5. TRẢ VỀ KẾT QUẢ
        # =====================================
        result = {
            'summary': {
                'total_discounts': total_discounts,
                'active_discounts': active_discounts,
                'discounted_products': discounted_products_count,
                'total_discount_amount': round(total_discount_amount, 2),
                'total_revenue_from_discounted': round(total_revenue_from_discounted, 2)
            },
            'discount_by_level': discount_by_level,
            'top_active_discounts': top_active_discounts,  # ✅ THÊM DÒNG NÀY
            'top_discounted_products': top_discounted_products
        }
        
        return result
    
        # services/report_service.py - THÊM METHOD NÀY

    # =====================================
    # BÁO CÁO MÃ GIẢM GIÁ (COUPON)
    # =====================================
    @staticmethod
    def get_coupon_report(start_date, end_date):
        """
        BÁO CÁO MÃ GIẢM GIÁ
        
        Args:
            start_date: string (YYYY-MM-DD)
            end_date: string (YYYY-MM-DD)
        
        Returns:
            dict: Dữ liệu báo cáo mã giảm giá
        """
        
        from models.coupon import Coupon
        from models.order import Order
        
        # Parse dates
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
        
        now = datetime.now()
        
        # =====================================
        # 1. TỔNG QUAN
        # =====================================
        
        # Tổng số coupon
        total_coupons = Coupon.query.count()
        
        # Số coupon đang active (theo thời gian)
        active_coupons = Coupon.query.filter(
            Coupon.is_active == True,
            db.or_(
                Coupon.start_at.is_(None),
                Coupon.start_at <= now
            ),
            db.or_(
                Coupon.end_at.is_(None),
                Coupon.end_at >= now
            )
        ).count()
        
        # Số đơn hàng có sử dụng coupon trong kỳ
        orders_with_coupon = Order.query.filter(
            Order.created_at >= start,
            Order.created_at <= end,
            Order.coupon_code.isnot(None),
            Order.coupon_code != ''
        ).count()
        
        # Tổng tiền giảm từ coupon trong kỳ
        total_discount_amount = db.session.query(
            func.coalesce(func.sum(Order.discount_amount), 0)
        ).filter(
            Order.created_at >= start,
            Order.created_at <= end,
            Order.coupon_code.isnot(None),
            Order.coupon_code != ''
        ).scalar() or 0
        
        # =====================================
        # 2. TOP MÃ GIẢM GIÁ ĐƯỢC SỬ DỤNG NHIỀU NHẤT
        # =====================================
        top_coupons = db.session.query(
            Order.coupon_code,
            func.count(Order.id).label('usage_count'),
            func.sum(Order.discount_amount).label('total_discount')
        ).filter(
            Order.created_at >= start,
            Order.created_at <= end,
            Order.coupon_code.isnot(None),
            Order.coupon_code != ''
        ).group_by(
            Order.coupon_code
        ).order_by(
            func.count(Order.id).desc()
        ).limit(10).all()
        
        top_coupons_data = []
        for row in top_coupons:
            avg_discount = 0
            if row.usage_count > 0:
                avg_discount = round(float(row.total_discount) / row.usage_count, 2)
            top_coupons_data.append({
                'code': row.coupon_code,
                'usage_count': row.usage_count,
                'total_discount': round(float(row.total_discount or 0), 2),
                'avg_discount_per_order': avg_discount
            })
        
        # =====================================
        # 3. XU HƯỚNG SỬ DỤNG COUPON THEO NGÀY
        # =====================================
        usage_by_date = db.session.query(
            func.date(Order.created_at).label('date'),
            func.count(Order.id).label('count')
        ).filter(
            Order.created_at >= start,
            Order.created_at <= end,
            Order.coupon_code.isnot(None),
            Order.coupon_code != ''
        ).group_by(
            func.date(Order.created_at)
        ).order_by(
            func.date(Order.created_at)
        ).all()
        
        # Tạo map để tra cứu nhanh
        usage_map = {row.date: row.count for row in usage_by_date}
        
        # Tạo đủ các ngày
        coupon_usage_by_date = []
        current = start
        while current < end:
            date_str = current.strftime('%d/%m')
            count = usage_map.get(current.date(), 0)
            coupon_usage_by_date.append({
                'date': date_str,
                'count': count
            })
            current += timedelta(days=1)
        
        # =====================================
        # 4. DANH SÁCH COUPON ĐANG HIỆU LỰC
        # =====================================
        active_coupons_list = Coupon.query.filter(
            Coupon.is_active == True,
            db.or_(
                Coupon.start_at.is_(None),
                Coupon.start_at <= now
            ),
            db.or_(
                Coupon.end_at.is_(None),
                Coupon.end_at >= now
            )
        ).order_by(Coupon.created_at.desc()).limit(10).all()
        
        active_coupons_data = []
        for coupon in active_coupons_list:
            active_coupons_data.append({
                'id': coupon.id,
                'code': coupon.code,
                'discount_type': coupon.discount_type,
                'discount_value': float(coupon.discount_value),
                'min_order_value': float(coupon.min_order_value) if coupon.min_order_value else None,
                'max_discount': float(coupon.max_discount) if coupon.max_discount else None,
                'usage_limit': coupon.usage_limit,
                'used_count': coupon.used_count or 0,
                'start_at': coupon.start_at.isoformat() if coupon.start_at else None,
                'end_at': coupon.end_at.isoformat() if coupon.end_at else None,
                'is_active': coupon.is_active
            })
        
        # =====================================
        # 5. TRẢ VỀ KẾT QUẢ
        # =====================================
        result = {
            'summary': {
                'total_coupons': total_coupons,
                'active_coupons': active_coupons,
                'orders_with_coupon': orders_with_coupon,
                'total_discount_amount': round(float(total_discount_amount), 2)
            },
            'top_coupons': top_coupons_data,
            'coupon_usage_by_date': coupon_usage_by_date,
            'active_coupons': active_coupons_data
        }
        
        return result