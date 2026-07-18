# backend/chat_api.py
from flask import Blueprint, request, jsonify, session
from openai import OpenAI
from config import config
import time

# Tạo blueprint cho chat routes
chat_bp = Blueprint('chat', __name__, url_prefix='/api/chat')

# Khởi tạo OpenAI client với DeepSeek endpoint
client = OpenAI(
    base_url=config.DEEPSEEK_API_URL,
    api_key=config.DEEPSEEK_API_KEY
)

# System prompt cho chatbot (bạn có thể tùy chỉnh)
SYSTEM_PROMPT = """Bạn là trợ lý hỗ trợ khách hàng thân thiện và chuyên nghiệp cho một cửa hàng thương mại điện tử.

Nhiệm vụ của bạn:
- Trả lời các câu hỏi về sản phẩm, giá cả, chính sách vận chuyển
- Giúp khách hàng tìm kiếm sản phẩm phù hợp
- Hướng dẫn khách hàng cách đặt hàng, thanh toán
- Giải đáp thắc mắc về đổi trả, bảo hành

Nguyên tắc:
- Luôn lịch sự, thân thiện và chuyên nghiệp
- Trả lời ngắn gọn, dễ hiểu, bằng tiếng Việt
- Nếu không biết câu trả lời, hãy nói "Tôi sẽ chuyển bạn đến nhân viên hỗ trợ để được tư vấn chi tiết hơn ạ."
- Không tự ý tạo ra thông tin không có thật về sản phẩm
"""

def get_chat_history():
    """Lấy lịch sử chat từ session"""
    if 'chat_history' not in session:
        session['chat_history'] = []
    return session['chat_history']

def save_chat_history(history):
    """Lưu lịch sử chat vào session"""
    # Chỉ giữ lại MAX_HISTORY_LENGTH tin nhắn gần nhất
    if len(history) > config.MAX_HISTORY_LENGTH * 2:  # *2 vì mỗi lượt có user + assistant
        history = history[-config.MAX_HISTORY_LENGTH * 2:]
    session['chat_history'] = history
    session.modified = True

@chat_bp.route('/send', methods=['POST'])
def send_message():
    """
    Endpoint gửi tin nhắn và nhận phản hồi từ AI
    """
    try:
        # Lấy dữ liệu từ request
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Invalid request body'}), 400
            
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({'error': 'Message is required'}), 400
        
        # Lấy lịch sử chat
        history = get_chat_history()
        
        # Xây dựng messages array cho API
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *history,  # Lịch sử chat trước đó
            {"role": "user", "content": user_message}
        ]
        
        # Gọi DeepSeek API (miễn phí!)
        start_time = time.time()
        
        response = client.chat.completions.create(
            model=config.DEEPSEEK_MODEL,
            messages=messages,
            max_tokens=config.MAX_TOKENS,
            temperature=config.TEMPERATURE
        )
        
        elapsed_time = (time.time() - start_time) * 1000  # ms
        
        # Lấy nội dung phản hồi
        assistant_message = response.choices[0].message.content
        
        # Lưu lịch sử (lưu cả tin nhắn user và assistant)
        history.append({"role": "user", "content": user_message})
        history.append({"role": "assistant", "content": assistant_message})
        save_chat_history(history)
        
        # Trả về response
        return jsonify({
            'success': True,
            'response': assistant_message,
            'session_id': session.get('session_id', 'default'),
            'latency_ms': round(elapsed_time, 2)
        })
        
    except Exception as e:
        print(f"Error in send_message: {str(e)}")
        return jsonify({
            'error': 'Có lỗi xảy ra, vui lòng thử lại sau',
            'details': str(e) if config.FLASK_DEBUG else None
        }), 500

@chat_bp.route('/clear', methods=['POST'])
def clear_history():
    """Xóa lịch sử chat"""
    session.pop('chat_history', None)
    session.pop('session_id', None)
    return jsonify({'success': True, 'message': 'History cleared'})

@chat_bp.route('/history', methods=['GET'])
def get_history():
    """Lấy lịch sử chat hiện tại"""
    history = get_chat_history()
    return jsonify({
        'success': True,
        'history': history,
        'count': len(history)
    })

@chat_bp.route('/health', methods=['GET'])
def health_check():
    """Kiểm tra API có hoạt động không"""
    return jsonify({
        'status': 'ok',
        'api_configured': bool(config.DEEPSEEK_API_URL)
    })