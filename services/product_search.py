# backend/services/product_search.py
from extensions import db
from models.product import Product, ProductVariant
from models.category import Category
# from models.brand import Brand
from sqlalchemy import or_
import re

class ProductSearchService:
    """Service tìm kiếm sản phẩm LEGO và mô hình xe 1:64"""
    
    # ==== ÁNH XẠ TỪ KHÓA → DANH MỤC CHA ====
    KEYWORD_TO_CATEGORY = {
        # Xe mô hình (Diecast car - category_id=2)
        'xe': 'Diecast car',
        'mô hình xe': 'Diecast car',
        'diecast': 'Diecast car',
        'ô tô': 'Diecast car',
        'siêu xe': 'Diecast car',
        'ferrari': 'Diecast car',
        'porsche': 'Diecast car',
        'lamborghini': 'Diecast car',
        'bugatti': 'Diecast car',
        'mclaren': 'Diecast car',
        'koenigsegg': 'Diecast car',
        'mazda': 'Diecast car',
        '1:64': 'Diecast car',
        '1/64': 'Diecast car',
        'time micro': 'Diecast car',
        'pop race': 'Diecast car',
        'timetop': 'Diecast car',
        
        # LEGO
        'lego': 'LEGO',
        'xếp hình': 'LEGO',
        'lắp ráp': 'LEGO',
        'technic': 'LEGO',
        'city': 'LEGO',
        'ninjago': 'LEGO',
        'super heroes': 'LEGO',
        'batman': 'LEGO',
        'spider man': 'LEGO',
        'spiderman': 'LEGO',
    }
    
    @staticmethod
    def get_category_hierarchy():
        """Lấy cấu trúc danh mục cha-con"""
        categories = Category.query.all()
        hierarchy = {}
        for cat in categories:
            hierarchy[cat.id] = {
                'name': cat.name,
                'parent_id': cat.parent_id,
                'children': []
            }
        
        for cat_id, cat_info in hierarchy.items():
            if cat_info['parent_id']:
                parent = hierarchy.get(cat_info['parent_id'])
                if parent:
                    parent['children'].append(cat_id)
        
        return hierarchy
    
    @staticmethod
    def get_all_subcategory_ids(category_id, hierarchy):
        """Lấy tất cả ID của danh mục con (đệ quy)"""
        ids = [category_id]
        for child_id in hierarchy.get(category_id, {}).get('children', []):
            ids.extend(ProductSearchService.get_all_subcategory_ids(child_id, hierarchy))
        return ids
    
    @staticmethod
    def detect_category_from_message(message):
        """Phát hiện danh mục cha từ tin nhắn"""
        message_lower = message.lower()
        
        for keyword, category_name in ProductSearchService.KEYWORD_TO_CATEGORY.items():
            if keyword in message_lower:
                return category_name
        
        return None
    
    @staticmethod
    def extract_keywords(message):
        """Trích xuất từ khóa từ tin nhắn"""
        message_lower = message.lower()
        
        # Từ khóa về giá
        price_keywords = {
            'dưới 500k': (0, 500000),
            'dưới 1 triệu': (0, 1000000),
            'dưới 1tr': (0, 1000000),
            '500k-1tr': (500000, 1000000),
            '1-3 triệu': (1000000, 3000000),
            '1-3tr': (1000000, 3000000),
            '3-5 triệu': (3000000, 5000000),
            '3-5tr': (3000000, 5000000),
            '5-10tr': (5000000, 10000000),
            'trên 5tr': (5000000, float('inf')),
            'trên 10tr': (10000000, float('inf'))
        }
        
        price_range = None
        for keyword, range_val in price_keywords.items():
            if keyword in message_lower:
                price_range = range_val
                break
        
        detected_category = ProductSearchService.detect_category_from_message(message)
        
        # Tìm thương hiệu xe
        car_brands = ['ferrari', 'porsche', 'lamborghini', 'bugatti', 'mclaren', 'koenigsegg', 'mazda']
        matched_brand = None
        for brand in car_brands:
            if brand in message_lower:
                matched_brand = brand.title()
                break
        
        return {
            'price_range': price_range,
            'detected_category': detected_category,
            'brand': matched_brand,
            'query': message_lower
        }
    
    @staticmethod
    def search_products_by_category(category_name, limit=5):
        """Tìm sản phẩm theo tên danh mục (chính xác, không theo từ khóa)"""
        hierarchy = ProductSearchService.get_category_hierarchy()
        category = Category.query.filter(Category.name == category_name).first()
        
        if not category:
            return []
        
        all_ids = ProductSearchService.get_all_subcategory_ids(category.id, hierarchy)
        
        query = Product.query.filter(
            Product.deleted_at.is_(None),
            Product.category_id.in_(all_ids)
        ).limit(limit * 2)
        
        products = query.all()
        
        # Lọc variants còn hàng và lấy giá
        valid_products = []
        for product in products:
            variants = ProductVariant.query.filter(
                ProductVariant.product_id == product.id,
                ProductVariant.deleted_at.is_(None),
                ProductVariant.quantity > 0
            ).all()
            
            if variants:
                prices = [float(v.price) for v in variants]
                product._min_price = min(prices)
                product._max_price = max(prices)
                product._variants = variants
                valid_products.append(product)
        
        return valid_products[:limit]
    
    @staticmethod
    def search_products(message, limit=5):
        """Tìm kiếm sản phẩm dựa trên tin nhắn"""
        keywords = ProductSearchService.extract_keywords(message)
        hierarchy = ProductSearchService.get_category_hierarchy()
        
        # ==== NẾU CÓ DANH MỤC ĐƯỢC PHÁT HIỆN ====
        if keywords['detected_category']:
            category = Category.query.filter(Category.name == keywords['detected_category']).first()
            
            if category:
                all_ids = ProductSearchService.get_all_subcategory_ids(category.id, hierarchy)
                query = Product.query.filter(
                    Product.deleted_at.is_(None),
                    Product.category_id.in_(all_ids)
                ).limit(limit * 2)
                
                products = query.all()
                
                # Lọc variants và giá
                filtered_products = []
                for product in products:
                    variants = ProductVariant.query.filter(
                        ProductVariant.product_id == product.id,
                        ProductVariant.deleted_at.is_(None),
                        ProductVariant.quantity > 0
                    ).all()
                    
                    if variants:
                        prices = [float(v.price) for v in variants]
                        min_price = min(prices)
                        max_price = max(prices)
                        
                        if keywords['price_range']:
                            low, high = keywords['price_range']
                            if min_price <= high and max_price >= low:
                                product._min_price = min_price
                                product._max_price = max_price
                                filtered_products.append(product)
                        else:
                            product._min_price = min_price
                            product._max_price = max_price
                            filtered_products.append(product)
                        
                        if len(filtered_products) >= limit:
                            break
                
                return filtered_products
        
        # ==== KHÔNG CÓ DANH MỤC, TÌM BÌNH THƯỜNG ====
        query = Product.query.filter(Product.deleted_at.is_(None))
        
        if keywords['brand']:
            brand = Brand.query.filter(Brand.name.ilike(f'%{keywords["brand"]}%')).first()
            if brand:
                query = query.filter(Product.brand_id == brand.id)
        
        if keywords['query'] and len(keywords['query']) > 3:
            stop_words = ['mua', 'tìm', 'muốn', 'có', 'bán', 'cho', 'em', 'anh', 'chị', 'tôi', 'mình']
            search_terms = [w for w in keywords['query'].split() if len(w) > 2 and w not in stop_words]
            for term in search_terms[:3]:
                query = query.filter(Product.name.ilike(f'%{term}%'))
        
        products = query.limit(limit * 2).all()
        
        filtered_products = []
        for product in products:
            variants = ProductVariant.query.filter(
                ProductVariant.product_id == product.id,
                ProductVariant.deleted_at.is_(None),
                ProductVariant.quantity > 0
            ).all()
            
            if variants:
                prices = [float(v.price) for v in variants]
                min_price = min(prices)
                
                if keywords['price_range']:
                    low, high = keywords['price_range']
                    if min_price >= low and min_price <= high:
                        product._min_price = min_price
                        filtered_products.append(product)
                else:
                    product._min_price = min_price
                    filtered_products.append(product)
                
                if len(filtered_products) >= limit:
                    break
        
        return filtered_products
    
    @staticmethod
    def format_products_for_prompt(products):
        """Định dạng sản phẩm ngắn gọn, đẹp"""
        if not products:
            return ""
        
        result = ""
        for idx, product in enumerate(products[:5], 1):
            # Lấy tên ngắn gọn
            name = product.name
            for prefix in ['TIME MICRO', 'POPRACE', 'TIMETOP', 'LEGO', 'SUPERHEROES', '1:64', 'Đồ Chơi Lắp Ráp']:
                name = name.replace(prefix, '')
            name = name.strip()[:50]
            
            price = f"{product._min_price:,.0f}đ" if hasattr(product, '_min_price') else "Liên hệ"
            result += f"{idx}. {name}\n   💰 {price}\n\n"
        
        return result