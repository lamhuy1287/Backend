# backend/services/conversation_state.py

class ConversationState:
    """Quản lý trạng thái hội thoại để tư vấn từng bước"""
    
    # Các bước trong conversation flow
    STEPS = {
        'START': 'start',
        'ASKING_PRODUCT_TYPE': 'asking_product_type',  # LEGO hay Xe?
        'ASKING_PURPOSE': 'asking_purpose',  # Mua cho ai?
        'ASKING_AGE': 'asking_age',  # Độ tuổi?
        'ASKING_THEME': 'asking_theme',  # Chủ đề LEGO?
        'ASKING_BRAND': 'asking_brand',  # Hãng xe?
        'ASKING_BUDGET': 'asking_budget',  # Ngân sách?
        'ASKING_SCALE': 'asking_scale',  # Tỷ lệ mô hình?
        'ASKING_CATEGORY': 'asking_category',  # Loại xe?
        'ASKING_OCCASION': 'asking_occasion',  # Mua làm quà?
        'ASKING_COLLECTOR': 'asking_collector',  # Sưu tầm?
        'SUGGESTING': 'suggesting',  # Đang gợi ý
        'COMPLETED': 'completed'
    }
    
    # Lựa chọn cho từng bước
    OPTIONS = {
        'product_type': ['LEGO', 'Xe mô hình', 'Cả hai'],
        'purpose': ['Cho bản thân', 'Cho trẻ em', 'Làm quà tặng'],
        'age_group': ['Dưới 10', '10-18', '18-30', 'Trên 30'],
        'lego_themes': ['Siêu xe', 'Kiến trúc', 'Star Wars', 'Marvel', 'Harry Potter', 'Thành phố', 'Technic', 'Speed Champions', 'Creator'],
        'car_brands': ['Ferrari', 'Lamborghini', 'Porsche', 'BMW', 'Mercedes', 'Audi', 'McLaren', 'Bugatti'],
        'budget_ranges': [
            ('Dưới 500k', 0, 500000),
            ('500k - 1 triệu', 500000, 1000000),
            ('1 - 3 triệu', 1000000, 3000000),
            ('3 - 5 triệu', 3000000, 5000000),
            ('5 - 10 triệu', 5000000, 10000000),
            ('Trên 10 triệu', 10000000, float('inf'))
        ],
        'car_scales': ['1:64', '1:43', '1:24', '1:18'],
        'car_types': ['Ô tô', 'Xe máy', 'Xe tải', 'Xe đua F1'],
        'occasions': ['Sinh nhật', 'Kỷ niệm', 'Giáng sinh', 'Tết', 'Đám cưới'],
        'collector_types': ['LEGO hiếm', 'Xe mô hình giới hạn', 'Cả hai']
    }
    
    @staticmethod
    def get_initial_state():
        """Trạng thái khởi tạo"""
        return {
            'step': 'START',
            'collected_info': {
                'product_type': None,
                'purpose': None,
                'age': None,
                'theme': None,
                'brand': None,
                'budget_min': None,
                'budget_max': None,
                'scale': None,
                'car_type': None,
                'occasion': None,
                'collector_type': None,
                'color': None,
                'gift_for': None
            },
            'suggested_products': [],
            'conversation_history': []
        }
    
    @staticmethod
    def update_state(session_state, step, key, value):
        """Cập nhật trạng thái"""
        session_state['step'] = step
        if key:
            session_state['collected_info'][key] = value
        return session_state
    
    @staticmethod
    def is_complete(session_state):
        """Kiểm tra đã thu thập đủ thông tin chưa"""
        info = session_state['collected_info']
        product_type = info.get('product_type')
        
        if product_type == 'LEGO':
            return info.get('budget_min') is not None and info.get('theme') is not None
        elif product_type == 'Xe mô hình':
            return info.get('budget_min') is not None and info.get('brand') is not None
        return False
    
    @staticmethod
    def get_next_question(state):
        """Xác định câu hỏi tiếp theo dựa trên trạng thái"""
        step = state['step']
        info = state['collected_info']
        
        if step == 'START' or step == 'COMPLETED':
            return {
                'question': 'Bạn đang quan tâm đến sản phẩm nào hơn?',
                'options': ConversationState.OPTIONS['product_type'],
                'context_key': 'product_type'
            }
        
        if step == 'ASKING_PRODUCT_TYPE':
            if info.get('product_type') == 'LEGO':
                return {
                    'question': 'Bạn mua cho ai?',
                    'options': ConversationState.OPTIONS['purpose'],
                    'context_key': 'purpose'
                }
            else:
                return {
                    'question': 'Bạn thích loại xe nào?',
                    'options': ConversationState.OPTIONS['car_types'],
                    'context_key': 'car_type'
                }
        
        if step == 'ASKING_PURPOSE':
            purpose = info.get('purpose')
            if purpose == 'Cho trẻ em':
                return {
                    'question': 'Bé bao nhiêu tuổi ạ?',
                    'options': ConversationState.OPTIONS['age_group'],
                    'context_key': 'age'
                }
            elif purpose == 'Làm quà tặng':
                return {
                    'question': 'Quà tặng cho ai?',
                    'options': ['Bé trai', 'Bé gái', 'Nam', 'Nữ'],
                    'context_key': 'gift_for'
                }
            else:
                # Cho bản thân
                if info.get('product_type') == 'LEGO':
                    return {
                        'question': 'Bạn thích chủ đề LEGO nào?',
                        'options': ConversationState.OPTIONS['lego_themes'][:8],
                        'context_key': 'theme'
                    }
                else:
                    return {
                        'question': 'Bạn thích hãng xe nào?',
                        'options': ConversationState.OPTIONS['car_brands'],
                        'context_key': 'brand'
                    }
        
        if step == 'ASKING_AGE':
            return {
                'question': 'Bạn thích chủ đề LEGO nào cho bé?',
                'options': ConversationState.OPTIONS['lego_themes'][:6],
                'context_key': 'theme'
            }
        
        if step == 'ASKING_GIFT_FOR':
            return {
                'question': 'Ngân sách của bạn khoảng bao nhiêu?',
                'options': [r[0] for r in ConversationState.OPTIONS['budget_ranges']],
                'context_key': 'budget'
            }
        
        if step in ['ASKING_THEME', 'ASKING_BRAND', 'ASKING_CATEGORY']:
            return {
                'question': 'Ngân sách của bạn khoảng bao nhiêu?',
                'options': [r[0] for r in ConversationState.OPTIONS['budget_ranges']],
                'context_key': 'budget'
            }
        
        if step == 'ASKING_BUDGET':
            return {
                'question': 'Bạn muốn xem thêm sản phẩm nào nữa không?',
                'options': ['Xem thêm', 'Xem chi tiết sản phẩm', 'Kết thúc'],
                'context_key': None
            }
        
        return None
    
    @staticmethod
    def parse_budget(budget_text):
        """Chuyển text ngân sách thành khoảng giá"""
        for name, min_val, max_val in ConversationState.OPTIONS['budget_ranges']:
            if budget_text in name or name in budget_text:
                return min_val, max_val
        return None, None