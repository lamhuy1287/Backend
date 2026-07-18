# services/admin_service.py

from datetime import datetime, timedelta

from sqlalchemy import (
    func,
    extract
)

from extensions import db

from models.user import User
from models.product import Product, ProductVariant
from models.order import Order, OrderItem

from utils.response import success


class AdminService:

    @staticmethod
    def dashboard():

        # =====================================
        # SUMMARY
        # =====================================

        total_products = Product.query.filter(
            Product.deleted_at.is_(None)
        ).count()

        total_users = User.query.filter(
            User.deleted_at.is_(None)
        ).count()

        total_orders = Order.query.count()

        total_revenue = db.session.query(
            func.coalesce(
                func.sum(Order.total_price),
                0
            )
        ).filter(
            Order.status == "completed"
        ).scalar()

        # =====================================
        # CURRENT MONTH / PREVIOUS MONTH
        # =====================================

        now = datetime.utcnow()

        current_month = now.month
        current_year = now.year

        # Xác định tháng và năm trước cho doanh thu tháng trước
        if current_month == 1:
            previous_month = 12
            previous_month_year = current_year - 1
        else:
            previous_month = current_month - 1
            previous_month_year = current_year

        # =====================================
        # CURRENT MONTH REVENUE
        # =====================================

        current_month_revenue = (
            db.session.query(
                func.coalesce(
                    func.sum(Order.total_price),
                    0
                )
            )
            .filter(
                Order.status == "completed",
                extract(
                    "month",
                    Order.created_at
                ) == current_month,
                extract(
                    "year",
                    Order.created_at
                ) == current_year
            )
            .scalar()
        )

        # =====================================
        # RECENT ORDERS (LAST 30 DAYS)
        # =====================================

        last_30_days = now - timedelta(days=30)

        report_period = {
            "from": last_30_days.strftime("%Y-%m-%d"),
            "to": now.strftime("%Y-%m-%d")
        }

        # =====================================
        # DAILY REVENUE (LAST 30 DAYS)
        # =====================================

        daily_revenue_rows = (
            db.session.query(
                func.date(Order.created_at).label("date"),
                func.coalesce(
                    func.sum(Order.total_price),
                    0
                ).label("revenue")
            )
            .filter(
                Order.status == "completed",
                Order.created_at >= last_30_days
            )
            .group_by(
                func.date(Order.created_at)
            )
            .all()
        )

        daily_revenue_map = {
            str(row.date): float(row.revenue)
            for row in daily_revenue_rows
        }

        daily_revenue = []

        for i in range(30):

            day = (
                last_30_days + timedelta(days=i)
            ).date()

            daily_revenue.append({
                "date": day.strftime("%Y-%m-%d"),
                "revenue": daily_revenue_map.get(
                    str(day),
                    0
                )
            })

        recent_revenue = (
            db.session.query(
                func.coalesce(
                    func.sum(Order.total_price),
                    0
                )
            )
            .filter(
                Order.status == "completed",
                Order.created_at >= last_30_days
            )
            .scalar()
        )

        new_orders_30d = Order.query.filter(
            Order.created_at >= last_30_days
        ).count()

        returned_orders_30d = Order.query.filter(
            Order.status == "return_requested",
            Order.created_at >= last_30_days
        ).count()

        cancelled_orders_30d = Order.query.filter(
            Order.status == "cancelled",
            Order.created_at >= last_30_days
        ).count()

        # =====================================
        # REVENUE COMPARISON LAST 2 YEARS
        # =====================================

        # Định nghĩa năm hiện tại và năm trước
        previous_year = current_year - 1

        revenue_rows = (
            db.session.query(
                extract(
                    "year",
                    Order.created_at
                ).label("year"),
                extract(
                    "month",
                    Order.created_at
                ).label("month"),
                func.coalesce(
                    func.sum(Order.total_price),
                    0
                ).label("revenue")
            )
            .filter(
                Order.status == "completed",
                extract(
                    "year",
                    Order.created_at
                ).in_([
                    previous_year,
                    current_year
                ])
            )
            .group_by(
                extract(
                    "year",
                    Order.created_at
                ),
                extract(
                    "month",
                    Order.created_at
                )
            )
            .all()
        )

        # Khởi tạo mảng 12 tháng với giá trị 0
        revenue_compare = [
            {
                "month": month,
                "previous_year": 0,
                "current_year": 0
            }
            for month in range(1, 13)
        ]

        # Đổ dữ liệu vào đúng cột
        for row in revenue_rows:
            month = int(row.month)
            year = int(row.year)
            revenue = float(row.revenue)
            
            if year == previous_year:
                revenue_compare[month - 1]["previous_year"] = revenue
            elif year == current_year:
                revenue_compare[month - 1]["current_year"] = revenue

        # =====================================
        # PREVIOUS MONTH REVENUE
        # =====================================

        previous_month_revenue = (
            db.session.query(
                func.coalesce(
                    func.sum(Order.total_price),
                    0
                )
            )
            .filter(
                Order.status == "completed",
                extract(
                    "month",
                    Order.created_at
                ) == previous_month,
                extract(
                    "year",
                    Order.created_at
                ) == previous_month_year
            )
            .scalar()
        )

        growth_percent = 0

        if float(previous_month_revenue) > 0:

            growth_percent = round(
                (
                    (
                        float(current_month_revenue)
                        -
                        float(previous_month_revenue)
                    )
                    /
                    float(previous_month_revenue)
                ) * 100,
                2
            )

        # =====================================
        # TODAY REVENUE
        # =====================================
        
        today = now.date()
        today_start = datetime.combine(today, datetime.min.time())
        today_end = datetime.combine(today, datetime.max.time())
        
        today_revenue = (
            db.session.query(
                func.coalesce(
                    func.sum(Order.total_price),
                    0
                )
            )
            .filter(
                Order.status == "completed",
                Order.created_at >= today_start,
                Order.created_at <= today_end
            )
            .scalar()
        )

        # =====================================
        # ORDERS BY MONTH
        # =====================================

        monthly_orders = (
            db.session.query(
                extract(
                    "year",
                    Order.created_at
                ).label("year"),

                extract(
                    "month",
                    Order.created_at
                ).label("month"),

                func.count(
                    Order.id
                ).label("count")
            )
            .group_by(
                extract(
                    "year",
                    Order.created_at
                ),
                extract(
                    "month",
                    Order.created_at
                )
            )
            .order_by(
                extract(
                    "year",
                    Order.created_at
                ),
                extract(
                    "month",
                    Order.created_at
                )
            )
            .all()
        )

        orders_map = {
            f"{int(row.year)}-{int(row.month):02d}": row.count
            for row in monthly_orders
        }

        orders_by_month = []

        for month in range(1, 13):

            label = f"{current_year}-{month:02d}"

            orders_by_month.append({
                "year": current_year,
                "month": month,
                "label": label,
                "count": orders_map.get(label, 0)
            })

        # =====================================
        # ORDER STATUS REPORT (LAST 30 DAYS)
        # =====================================

        status_labels = {
            "pending": "Chưa gửi hàng",
            "confirmed": "Đã xác nhận",
            "shipping": "Đã gửi hàng",
            "completed": "Hoàn thành",
            "cancelled": "Hủy",
            "return_requested": "Yêu cầu hoàn"
        }

        status_rows = (
            db.session.query(
                Order.status,
                func.count(Order.id)
            )
            .filter(
                Order.created_at >= last_30_days
            )
            .group_by(
                Order.status
            )
            .all()
        )

        total_recent_orders = sum(
            row[1]
            for row in status_rows
        )

        order_status_report = []

        for status, count in status_rows:

            percent = 0

            if total_recent_orders > 0:
                percent = round(
                    count * 100 / total_recent_orders,
                    2
                )

            order_status_report.append({
                "status": status,
                "label": status_labels.get(status, status),
                "count": count,
                "percent": percent
            })

        # =====================================
        # TOP / LOW PRODUCTS
        # =====================================

        top_products_rows = (
            db.session.query(
                Product.id,
                Product.name,
                func.sum(
                    OrderItem.quantity
                ).label("sold")
            )
            .join(
                ProductVariant,
                ProductVariant.id == OrderItem.product_variant_id
            )
            .join(
                Product,
                Product.id == ProductVariant.product_id
            )
            .join(
                Order,
                Order.id == OrderItem.order_id
            )
            .filter(
                Order.status == "completed"
            )
            .group_by(
                Product.id,
                Product.name
            )
            .order_by(
                func.sum(
                    OrderItem.quantity
                ).desc()
            )
            .limit(5)
            .all()
        )

        low_products_rows = (
            db.session.query(
                Product.id,
                Product.name,
                func.sum(
                    OrderItem.quantity
                ).label("sold")
            )
            .join(
                ProductVariant,
                ProductVariant.id == OrderItem.product_variant_id
            )
            .join(
                Product,
                Product.id == ProductVariant.product_id
            )
            .join(
                Order,
                Order.id == OrderItem.order_id
            )
            .filter(
                Order.status == "completed"
            )
            .group_by(
                Product.id,
                Product.name
            )
            .order_by(
                func.sum(
                    OrderItem.quantity
                ).asc()
            )
            .limit(5)
            .all()
        )

        top_products = [
            {
                "id": row.id,
                "name": row.name,
                "sold": int(row.sold or 0)
            }
            for row in top_products_rows
        ]

        low_products = [
            {
                "id": row.id,
                "name": row.name,
                "sold": int(row.sold or 0)
            }
            for row in low_products_rows
        ]

        # =====================================
        # ORDER STATUS
        # =====================================

        pending_orders = Order.query.filter(
            Order.status == "pending"
        ).count()

        completed_orders = Order.query.filter(
            Order.status == "completed"
        ).count()

        cancelled_orders = Order.query.filter(
            Order.status == "cancelled"
        ).count()

        shipping_orders = Order.query.filter(
            Order.status == "shipping"
        ).count()

        confirmed_orders = Order.query.filter(
            Order.status == "confirmed"
        ).count()

        # =====================================
        # RESPONSE
        # =====================================

        return success(
            "Dashboard statistics",
            {

                "report_period":
                    report_period,

                "summary": {

                    "total_products":
                        total_products,

                    "total_users":
                        total_users,

                    "total_orders":
                        total_orders,

                    "total_revenue":
                        float(total_revenue)
                },

                "revenue": {

                    "today":
                        float(today_revenue),

                    "current_month":
                        float(current_month_revenue),

                    "previous_month":
                        float(previous_month_revenue),

                    "last_30_days":
                        float(recent_revenue),

                    "growth_percent":
                        growth_percent
                },

                "daily_revenue":
                    daily_revenue,

                "recent_orders": {

                    "new_orders":
                        new_orders_30d,

                    "returned_orders":
                        returned_orders_30d,

                    "cancelled_orders":
                        cancelled_orders_30d
                },

                "revenue_compare":
                    revenue_compare,

                "orders_by_month":
                    orders_by_month,

                "order_status_report":
                    order_status_report,

                "top_products":
                    top_products,

                "low_products":
                    low_products,

                "status_summary": {

                    "pending":
                        pending_orders,

                    "confirmed":
                        confirmed_orders,

                    "shipping":
                        shipping_orders,

                    "completed":
                        completed_orders,

                    "cancelled":
                        cancelled_orders
                }
            }
        )