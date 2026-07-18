# routes/admin_routes.py

from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from services.admin_service import AdminService
from services.user_service import UserService
from services.report_service import ReportService
from utils.response import success, error

admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/api/admin"
)


# =====================================
# DASHBOARD (GIỮ NGUYÊN)
# =====================================

@admin_bp.route(
    "/dashboard",
    methods=["GET"]
)
@jwt_required()
def dashboard():
    return AdminService.dashboard()


# =====================================
# USER MANAGEMENT
# =====================================

@admin_bp.route("/users", methods=["GET"])
@jwt_required()
def get_all_users():
    """
    GET /api/admin/users
    Query params:
    - page: int (default 1)
    - limit: int (default 10)
    - sort_by: successful_orders | name | email | total_spent (default successful_orders)
    - sort_order: asc | desc (default desc)
    """
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 10))
    sort_by = request.args.get("sort_by", "successful_orders")
    sort_order = request.args.get("sort_order", "desc")
    
    return UserService.get_all_users_with_stats(
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order
    )


@admin_bp.route("/users/search", methods=["GET"])
@jwt_required()
def search_users():
    """
    GET /api/admin/users/search?keyword=xxx&page=1&limit=10
    """
    keyword = request.args.get("keyword", "")
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 10))
    
    if not keyword:
        return get_all_users()
    
    return UserService.search_users(keyword, page, limit)


@admin_bp.route("/users/<int:user_id>", methods=["GET"])
@jwt_required()
def get_user_detail(user_id):
    """
    GET /api/admin/users/<user_id>
    """
    return UserService.get_user_detail(user_id)


# =====================================
# REPORTS - BÁO CÁO THỐNG KÊ CHI TIẾT
# =====================================

@admin_bp.route("/reports/revenue", methods=["GET"])
@jwt_required()
def get_revenue_report():
    """
    GET /api/admin/reports/revenue
    Báo cáo doanh thu chi tiết
    
    Query params:
    - start_date: string (YYYY-MM-DD)
    - end_date: string (YYYY-MM-DD)
    - compare_mode: previous_period | previous_year (default: previous_period)
    """
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    compare_mode = request.args.get('compare_mode', 'previous_period')
    
    if not start_date or not end_date:
        return error("Vui lòng cung cấp start_date và end_date", 400)
    
    try:
        result = ReportService.get_revenue_report(start_date, end_date, compare_mode)
        return success("Báo cáo doanh thu", result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error(str(e), 500)


@admin_bp.route("/reports/orders", methods=["GET"])
@jwt_required()
def get_order_report():
    """
    GET /api/admin/reports/orders
    Báo cáo đơn hàng chi tiết
    
    Query params:
    - start_date: string (YYYY-MM-DD)
    - end_date: string (YYYY-MM-DD)
    """
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date or not end_date:
        return error("Vui lòng cung cấp start_date và end_date", 400)
    
    try:
        result = ReportService.get_order_report(start_date, end_date)
        return success("Báo cáo đơn hàng", result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error(str(e), 500)


@admin_bp.route("/reports/customers", methods=["GET"])
@jwt_required()
def get_customer_report():
    """
    GET /api/admin/reports/customers
    Báo cáo khách hàng chi tiết
    
    Query params:
    - start_date: string (YYYY-MM-DD)
    - end_date: string (YYYY-MM-DD)
    """
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date or not end_date:
        return error("Vui lòng cung cấp start_date và end_date", 400)
    
    try:
        result = ReportService.get_customer_report(start_date, end_date)
        return success("Báo cáo khách hàng", result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error(str(e), 500)


@admin_bp.route("/reports/products", methods=["GET"])
@jwt_required()
def get_product_report():
    """
    GET /api/admin/reports/products
    Báo cáo sản phẩm chi tiết
    
    Query params:
    - start_date: string (YYYY-MM-DD)
    - end_date: string (YYYY-MM-DD)
    - product_id: int (optional) - Lọc theo sản phẩm cụ thể
    """
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    product_id = request.args.get('product_id')
    
    if not start_date or not end_date:
        return error("Vui lòng cung cấp start_date và end_date", 400)
    
    if product_id:
        product_id = int(product_id)
    
    try:
        result = ReportService.get_product_report(start_date, end_date, product_id)
        return success("Báo cáo sản phẩm", result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error(str(e), 500)


@admin_bp.route("/reports/coupons", methods=["GET"])
@jwt_required()
def get_coupon_report():
    """
    GET /api/admin/reports/coupons
    Báo cáo khuyến mãi chi tiết
    
    Query params:
    - start_date: string (YYYY-MM-DD)
    - end_date: string (YYYY-MM-DD)
    """
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date or not end_date:
        return error("Vui lòng cung cấp start_date và end_date", 400)
    
    try:
        result = ReportService.get_coupon_report(start_date, end_date)
        return success("Báo cáo khuyến mãi", result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error(str(e), 500)


# =====================================
# DISCOUNT REPORT - BÁO CÁO GIẢM GIÁ SẢN PHẨM
# =====================================

@admin_bp.route("/reports/discounts", methods=["GET"])
@jwt_required()
def get_discount_report():
    """
    GET /api/admin/reports/discounts
    Báo cáo giảm giá sản phẩm (Discount)
    
    Query params:
    - start_date: string (YYYY-MM-DD)
    - end_date: string (YYYY-MM-DD)
    
    Returns:
    - summary: Tổng quan về discount
    - discount_by_level: Phân bố theo cấp độ (variant, product, category)
    - top_active_discounts: Top discount đang hiệu lực
    - top_discounted_products: Top sản phẩm được giảm giá nhiều nhất
    """
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date or not end_date:
        return error("Vui lòng cung cấp start_date và end_date", 400)
    
    try:
        result = ReportService.get_discount_report(start_date, end_date)
        return success("Báo cáo giảm giá sản phẩm", result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error(str(e), 500)


# =====================================
# HEALTH CHECK
# =====================================

@admin_bp.route("/health", methods=["GET"])
def health_check():
    """Kiểm tra trạng thái API"""
    return success("API is running", {"status": "healthy"})


# =====================================
# EXPORT REPORTS (Xuất báo cáo) - TÙY CHỌN
# =====================================

@admin_bp.route("/reports/export/excel", methods=["GET"])
@jwt_required()
def export_report_excel():
    """
    GET /api/admin/reports/export/excel
    Xuất báo cáo ra file Excel (Tùy chọn - có thể bỏ qua nếu chưa cần)
    
    Query params:
    - type: revenue | orders | customers | products | coupons | discounts
    - start_date: string (YYYY-MM-DD)
    - end_date: string (YYYY-MM-DD)
    - format: excel | csv
    """
    report_type = request.args.get('type')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    file_format = request.args.get('format', 'excel')
    
    if not report_type or not start_date or not end_date:
        return error("Vui lòng cung cấp type, start_date và end_date", 400)
    
    try:
        # Tạm thời chưa implement export service
        return success("Tính năng đang phát triển", {"message": "Coming soon"})
    except Exception as e:
        return error(str(e), 500)