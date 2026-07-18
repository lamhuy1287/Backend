# backend/routes/chat_routes.py
from flask import Blueprint, request, jsonify, session
from config import Config
from models.category import Category
from models.product import Product, ProductVariant
from models.category import Brand  # SỬA: Brand từ models.brand
import time
import json
import re

chat_bp = Blueprint('chat', __name__)

# Khởi tạo Gemini client
try:
    from google import genai
    from google.genai import types
    
    if Config.GEMINI_API_KEY:
        client = genai.Client(api_key=Config.GEMINI_API_KEY)
        print(f"✅ Gemini client initialized")
    else:
        client = None
except Exception as e:
    print(f"❌ Gemini init error: {e}")
    client = None

# ==================== HÀM HỖ TRỢ ====================

def get_chat_history():
    if 'chat_history' not in session:
        session['chat_history'] = []
    return session['chat_history']

def save_chat_history(history):
    if len(history) > 20:
        history = history[-20:]
    session['chat_history'] = history
    session.modified = True

def get_last_search_results():
    return session.get('last_search_results', [])

def save_last_search_results(products):
    products_data = []
    for p in products[:10]:
        products_data.append({
            'id': p.id,
            'name': p.name,
            'product_code': p.product_code,
            'min_price': getattr(p, '_min_price', 0),
            'brand': p.brand.name if p.brand else '',
            'category': p.category.name if p.category else ''
        })
    session['last_search_results'] = products_data
    session.modified = True

def clear_last_search():
    session.pop('last_search_results', None)
    session.modified = True

def extract_product_code(message):
    patterns = [r'\b([A-Z]{2,4}\d{3,6})\b', r'\b(\d{5,6})\b']
    for pattern in patterns:
        match = re.search(pattern, message.upper())
        if match:
            return match.group(1)
    return None

def detect_category_from_query(message):
    """Phát hiện danh mục khách hàng đang muốn tìm"""
    msg_lower = message.lower()
    
    # Ưu tiên kiểm tra từ khóa rõ ràng
    if 'xe mô hình' in msg_lower or ('xe' in msg_lower and 'lego' not in msg_lower):
        return 'car'
    if 'lego' in msg_lower or 'xếp hình' in msg_lower or 'lắp ráp' in msg_lower:
        return 'lego'
    
    # Mặc định giữ nguyên context cũ
    return None

def get_all_products_with_variants():
    products = Product.query.filter(Product.deleted_at.is_(None)).all()
    valid_products = []
    for p in products:
        variants = ProductVariant.query.filter(
            ProductVariant.product_id == p.id,
            ProductVariant.deleted_at.is_(None),
            ProductVariant.quantity > 0
        ).all()
        if variants:
            prices = [float(v.price) for v in variants]
            p._min_price = min(prices)
            p._max_price = max(prices)
            valid_products.append(p)
    return valid_products

def search_products_intelligent(message, all_products):
    msg_lower = message.lower()
    words = re.findall(r'\b\w+\b', msg_lower)
    
    lego_sub_categories = {
        'technic': 'Technic', 'city': 'City', 'ninjago': 'NinjaGo',
        'super heroes': 'Super Heroes', 'batman': 'Super Heroes',
        'spider': 'Super Heroes', 'marvel': 'Super Heroes', 'dc': 'Super Heroes'
    }
    
    car_brands = ['porsche', 'ferrari', 'lamborghini', 'bugatti', 'mclaren', 'koenigsegg', 'mazda', 'audi', 'bmw', 'mercedes']
    
    want_lego = 'lego' in msg_lower or 'xếp hình' in msg_lower or 'lắp ráp' in msg_lower
    want_car = any(b in msg_lower for b in car_brands) or 'xe' in msg_lower or 'mô hình' in msg_lower or '1:64' in msg_lower
    
    if not want_lego and not want_car:
        want_lego = True
    
    detected_sub_category = None
    for kw, cat_name in lego_sub_categories.items():
        if kw in msg_lower:
            detected_sub_category = cat_name
            break
    
    detected_brand = None
    for brand in car_brands:
        if brand in msg_lower:
            detected_brand = brand.title()
            break
    
    results = []
    for p in all_products:
        score = 0
        name_lower = p.name.lower()
        category_name = p.category.name.lower() if p.category else ''
        brand_name = p.brand.name.lower() if p.brand else ''
        
        if want_lego and ('lego' in category_name or 'lego' in name_lower):
            score += 10
        elif want_car and ('diecast' in category_name or 'xe' in category_name):
            score += 10
        
        if detected_sub_category and detected_sub_category.lower() in category_name:
            score += 20
        
        if detected_brand and detected_brand.lower() in brand_name:
            score += 20
        
        stop_words = ['mua', 'tìm', 'muốn', 'có', 'bán', 'cho', 'em', 'anh', 'chị', 'tôi', 'mình', 'lego', 'xe', 'mô', 'hình', 'vài', 'mẫu']
        for word in words:
            if len(word) > 2 and word not in stop_words:
                if word in name_lower:
                    score += 5
        
        if score > 0:
            results.append((score, p))
    
    if not results and want_lego:
        for p in all_products:
            category_name = p.category.name.lower() if p.category else ''
            name_lower = p.name.lower()
            if 'lego' in category_name or 'lego' in name_lower:
                results.append((1, p))
    
    if not results and want_car:
        for p in all_products:
            category_name = p.category.name.lower() if p.category else ''
            name_lower = p.name.lower()
            if 'diecast' in category_name or 'xe' in category_name or '1:64' in name_lower:
                results.append((1, p))
    
    if not results:
        results = [(1, p) for p in all_products[:5]]
    
    results.sort(key=lambda x: x[0], reverse=True)
    return [p for score, p in results[:5]]

def format_product_response(products, search_term=""):
    if not products:
        return None
    
    is_lego = any('lego' in p.name.lower() or (p.category and 'lego' in p.category.name.lower()) for p in products)
    
    if is_lego:
        icon = "🧩"
        title = "LEGO"
        prefixes = ['LEGO', 'SUPERHEROES', 'Đồ Chơi Lắp Ráp', 'NINJAGO']
    else:
        icon = "🚗"
        title = "xe mô hình 1:64"
        prefixes = ['TIME MICRO', 'POPRACE', 'TIMETOP', '1:64', 'Timetop']
    
    if search_term:
        response = f"{icon} Dạ, theo yêu cầu **{search_term}** của anh/chị, em tìm được các mẫu {title}:\n\n"
    else:
        response = f"{icon} Dạ, shop em có các mẫu {title} nổi bật:\n\n"
    
    codes_to_save = []
    for i, p in enumerate(products[:5], 1):
        name = p.name
        for prefix in prefixes:
            name = name.replace(prefix, '')
        name = name.strip()[:55]
        
        code = f" (Mã: {p.product_code})" if p.product_code else ""
        price = f"{p._min_price:,.0f}đ" if hasattr(p, '_min_price') else "Liên hệ"
        response += f"{i}. {name}{code}\n   💰 {price}\n\n"
        
        if p.product_code:
            codes_to_save.append(p.product_code)
    
    save_last_search_results(products)
    response += "Anh/chị thích mẫu nào? Hãy cho em xin mã hoặc tên sản phẩm để tư vấn chi tiết ạ!"
    return response

def get_more_products():
    """Lấy thêm sản phẩm khác (chưa giới thiệu)"""
    last_results = get_last_search_results()
    
    if not last_results:
        return []
    
    shown_codes = [p.get('product_code') for p in last_results if p.get('product_code')]
    all_products = get_all_products_with_variants()
    
    # Xác định context
    first_result = last_results[0]
    first_category = first_result.get('category', '').lower()
    first_name = first_result.get('name', '').lower()
    
    is_lego_context = ('lego' in first_category or 
                       'lego' in first_name or
                       any(cat in first_category for cat in ['technic', 'city', 'ninjago', 'super heroes']))
    
    new_products = []
    for p in all_products:
        if p.product_code and p.product_code in shown_codes:
            continue
        
        category_name = p.category.name.lower() if p.category else ''
        name_lower = p.name.lower()
        
        if is_lego_context:
            if 'lego' in category_name or 'lego' in name_lower:
                new_products.append(p)
        else:
            if 'diecast' in category_name or 'xe' in category_name or '1:64' in name_lower:
                new_products.append(p)
        
        if len(new_products) >= 3:
            break
    
    return new_products

def get_car_products(limit=5):
    """Lấy danh sách sản phẩm xe mô hình"""
    all_products = get_all_products_with_variants()
    car_products = []
    for p in all_products:
        category_name = p.category.name.lower() if p.category else ''
        name_lower = p.name.lower()
        if 'diecast' in category_name or 'xe' in category_name or '1:64' in name_lower:
            car_products.append(p)
            if len(car_products) >= limit:
                break
    return car_products

# ==================== ROUTES ====================

@chat_bp.route('/health', methods=['GET', 'OPTIONS'])
def health_check():
    if request.method == 'OPTIONS':
        return '', 200
    return jsonify({'status': 'ok'})

@chat_bp.route('/send', methods=['POST', 'OPTIONS'])
def send_message():
    if request.method == 'OPTIONS':
        return '', 200
    
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({'error': 'Message is required'}), 400
        
        history = get_chat_history()
        msg_lower = user_message.lower()
        
        # ==== PHÁT HIỆN THAY ĐỔI DANH MỤC ====
        detected_category = detect_category_from_query(user_message)
        last_results = get_last_search_results()
        
        # Nếu phát hiện thay đổi danh mục (LEGO -> Xe hoặc ngược lại)
        if detected_category:
            if detected_category == 'car' and last_results:
                first_result = last_results[0] if last_results else {}
                first_category = first_result.get('category', '').lower()
                if 'lego' in first_category:
                    clear_last_search()
            elif detected_category == 'lego' and last_results:
                first_result = last_results[0] if last_results else {}
                first_category = first_result.get('category', '').lower()
                if 'diecast' in first_category or 'xe' in first_category:
                    clear_last_search()
        
        # ==== XỬ LÝ CHÀO HỎI ====
        if msg_lower in ['chào', 'hi', 'hello', 'xin chào']:
            clear_last_search()
            response = "👋 Em chào anh/chị! Em có thể tư vấn LEGO và mô hình xe tỷ lệ 1:64.\n\nAnh/chị muốn tìm mua sản phẩm gì ạ?"
            history.append({"role": "user", "content": user_message})
            history.append({"role": "assistant", "content": response})
            save_chat_history(history)
            return jsonify({'success': True, 'response': response})
        
        # ==== XỬ LÝ CẢM ƠN ====
        if any(word in msg_lower for word in ['cảm ơn', 'thanks', 'ok', 'oke']):
            response = "Dạ, không có gì ạ! Anh/chị có cần em tư vấn thêm về sản phẩm nào khác không ạ? 😊"
            history.append({"role": "user", "content": user_message})
            history.append({"role": "assistant", "content": response})
            save_chat_history(history)
            return jsonify({'success': True, 'response': response})
        
        # ==== XỬ LÝ TÌM XE MÔ HÌNH ====
        if ('xe mô hình' in msg_lower or ('xe' in msg_lower and 'lego' not in msg_lower) or '1:64' in msg_lower):
            clear_last_search()
            car_products = get_car_products(5)
            
            if car_products:
                response = "🚗 Dạ, shop em có các mẫu xe mô hình 1:64:\n\n"
                prefixes = ['TIME MICRO', 'POPRACE', 'TIMETOP', '1:64']
                for i, p in enumerate(car_products[:5], 1):
                    name = p.name
                    for prefix in prefixes:
                        name = name.replace(prefix, '')
                    name = name.strip()[:50]
                    code = f" (Mã: {p.product_code})" if p.product_code else ""
                    price = f"{p._min_price:,.0f}đ"
                    response += f"{i}. {name}{code}\n   💰 {price}\n\n"
                response += "Anh/chị thích mẫu nào? Hãy cho em xin mã để tư vấn chi tiết ạ!"
                save_last_search_results(car_products[:5])
            else:
                response = "Dạ, hiện tại shop chưa có mẫu xe mô hình nào. Anh/chị vui lòng quay lại sau ạ!"
            
            history.append({"role": "user", "content": user_message})
            history.append({"role": "assistant", "content": response})
            save_chat_history(history)
            return jsonify({'success': True, 'response': response})
        
        # ==== XỬ LÝ XEM THÊM ====
        if any(phrase in msg_lower for phrase in ['thêm mẫu', 'xem thêm', 'thêm vài', 'mẫu khác', 'sản phẩm khác', 'vài mẫu', 'xem tiếp', 'thêm nữa']):
            new_products = get_more_products()
            
            if new_products:
                is_lego = any('lego' in p.name.lower() or (p.category and 'lego' in p.category.name.lower()) for p in new_products)
                icon = "🧩" if is_lego else "🚗"
                title = "LEGO" if is_lego else "xe mô hình 1:64"
                prefixes = ['LEGO', 'SUPERHEROES', 'Đồ Chơi Lắp Ráp', 'NINJAGO'] if is_lego else ['TIME MICRO', 'POPRACE', 'TIMETOP', '1:64']
                
                response = f"{icon} Dạ, em xin giới thiệu thêm các mẫu {title} khác:\n\n"
                for i, p in enumerate(new_products, 1):
                    name = p.name
                    for prefix in prefixes:
                        name = name.replace(prefix, '')
                    name = name.strip()[:50]
                    code = f" (Mã: {p.product_code})" if p.product_code else ""
                    price = f"{p._min_price:,.0f}đ"
                    response += f"{i}. {name}{code}\n   💰 {price}\n\n"
                response += "Anh/chị thích mẫu nào? Hãy cho em xin mã để tư vấn chi tiết ạ!"
            else:
                response = "Dạ, hiện tại shop đã hết mẫu mới. Anh/chị có thể tham khảo lại các mẫu đã giới thiệu ạ!"
            
            history.append({"role": "user", "content": user_message})
            history.append({"role": "assistant", "content": response})
            save_chat_history(history)
            return jsonify({'success': True, 'response': response})
        
        # ==== XỬ LÝ TÌM THEO MÃ SẢN PHẨM ====
        product_code = extract_product_code(user_message)
        if product_code:
            if ' / ' in product_code:
                product_code = product_code.split(' / ')[0]
            
            product = Product.query.filter(
                Product.product_code == product_code,
                Product.deleted_at.is_(None)
            ).first()
            
            if product:
                variants = ProductVariant.query.filter(
                    ProductVariant.product_id == product.id,
                    ProductVariant.deleted_at.is_(None),
                    ProductVariant.quantity > 0
                ).all()
                if variants:
                    price = f"{min(float(v.price) for v in variants):,.0f}đ"
                else:
                    price = "Liên hệ"
                
                brand = product.brand.name if product.brand else ""
                
                response = f"""🔍 **Thông tin chi tiết sản phẩm mã {product_code}:**

🧩 **{product.name[:80]}**
🏷️ Thương hiệu: {brand}
💰 Giá: {price}
📦 Tình trạng: Còn hàng

Anh/chị có muốn đặt mua sản phẩm này không ạ?"""
            else:
                response = f"Dạ, em không tìm thấy sản phẩm có mã {product_code}. Anh/chị vui lòng kiểm tra lại ạ!"
            
            history.append({"role": "user", "content": user_message})
            history.append({"role": "assistant", "content": response})
            save_chat_history(history)
            return jsonify({'success': True, 'response': response})
        
        # ==== XỬ LÝ TÌM KIẾM THÔNG MINH ====
        all_products = get_all_products_with_variants()
        products = search_products_intelligent(user_message, all_products)
        
        if products:
            search_term = ""
            if 'batman' in msg_lower:
                search_term = "LEGO Batman"
            elif 'city' in msg_lower:
                search_term = "LEGO City"
            elif 'technic' in msg_lower:
                search_term = "LEGO Technic"
            elif 'ninjago' in msg_lower:
                search_term = "LEGO Ninjago"
            
            response = format_product_response(products, search_term)
        else:
            response = "Dạ, em không tìm thấy sản phẩm phù hợp với yêu cầu của anh/chị. Anh/chị có thể thử với từ khóa khác ạ!"
        
        history.append({"role": "user", "content": user_message})
        history.append({"role": "assistant", "content": response})
        save_chat_history(history)
        
        return jsonify({'success': True, 'response': response})
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return jsonify({
            'success': True,
            'response': "Dạ, em xin lỗi! Hệ thống đang bận. Anh/chị vui lòng thử lại sau ạ. 🙏"
        }), 200

@chat_bp.route('/clear', methods=['POST', 'OPTIONS'])
def clear_history():
    if request.method == 'OPTIONS':
        return '', 200
    session.pop('chat_history', None)
    session.pop('last_search_results', None)
    return jsonify({'success': True})