# config.py
from datetime import timedelta
import os
from dotenv import load_dotenv

# Load environment variables (nếu có file .env)
load_dotenv()

class Config:

    SECRET_KEY = 'your-secret-key'

    # # Ko dùng password
    # SQLALCHEMY_DATABASE_URI = (
    #     'mysql+pymysql://root:@127.0.0.1:3306/project_3'
    # )

    # Dùng password
    SQLALCHEMY_DATABASE_URI = (
        'mysql+pymysql://root:root@127.0.0.1:8889/project_3'
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET_KEY = "super-secret-key"

    JWT_ACCESS_TOKEN_EXPIRES = timedelta(days=7)

    # =====================================
    # PAYOS
    # =====================================

    PAYOS_CLIENT_ID = "a7f2cad1-aceb-4083-a88a-847fb17616e9"

    PAYOS_API_KEY = "1a151b1a-aaec-4c3f-b899-b8ec67a360c5"

    PAYOS_CHECKSUM_KEY = "042ad14d7efbcffdabdfff0b798f5872a1610046c532d4b410071fe5b7f49cd7"

    PAYOS_RETURN_URL = (
        "http://localhost:5173/payment-success"
    )

    PAYOS_CANCEL_URL = (
        "http://localhost:5173/payment-cancel"
    )

    # =====================================
    # VNPAY
    # =====================================

    VNPAY_TMN_CODE = "V5Q34ECC"

    VNPAY_HASH_SECRET = (
        "0PN7TQYEER5NZ6VEKYIXKXH8WR7JL4Z1"
    )

    VNPAY_URL = (
        "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"
    )

    VNPAY_RETURN_URL = (
        "http://localhost:5555/api/orders/vnpay-return"
    )

    VNPAY_FRONTEND_SUCCESS_URL = (
        "http://localhost:5173/payment-success"
    )

    VNPAY_FRONTEND_CANCEL_URL = (
        "http://localhost:5173/payment-cancel"
    )

    # =====================================
    # MOMO
    # =====================================
    MOMO_PARTNER_CODE = "MOMO"
    MOMO_ACCESS_KEY = "F8BBA842ECF85"
    MOMO_SECRET_KEY = "K951B6PE1waDMi640xX08PD3vg6EkVlz"

    MOMO_RETURN_URL = "http://localhost:5173/payment-success"
    MOMO_NOTIFY_URL = "http://localhost:5000/api/orders/momo-ipn"

    # =====================================
    # CHATBOT AI (Gemini - Khuyến nghị cho đồ án)
    # =====================================
    
    # Gemini API Configuration
    # Lấy API key từ: https://aistudio.google.com
    # Tạo file .env và thêm: GEMINI_API_KEY=your_key_here
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
    
    # Model options (chọn 1 trong các model dưới đây):
    # - "gemini-2.5-flash"    : Nhanh, miễn phí, khuyến nghị cho chat
    # - "gemini-2.0-flash"    : Ổn định, phổ biến
    # - "gemini-1.5-flash"    : Cũ hơn nhưng vẫn tốt
    GEMINI_MODEL = "gemini-2.5-flash"
    
    # Chatbot Configuration
    CHAT_MAX_HISTORY = 20      # Số tin nhắn lưu trong session
    CHAT_MAX_TOKENS = 500      # Độ dài tối đa câu trả lời
    CHAT_TEMPERATURE = 0.7     # Độ sáng tạo (0-1, càng thấp càng chính xác)
    
    CHAT_SYSTEM_PROMPT = """Bạn là trợ lý bán hàng thân thiện.

QUY TẮC QUAN TRỌNG:
- Trả lời NGẮN GỌN, tối đa 3-4 câu
- KHÔNG liệt kê quá 3 sản phẩm cùng lúc
- Xưng "em", gọi khách là "anh/chị"
- Mỗi lần chỉ hỏi 1 câu
- Nếu chưa đủ thông tin, hãy hỏi thêm

VÍ DỤ:
- "Em chào anh/chị! Anh/chị muốn tìm LEGO hay mô hình xe ạ?"
- "Dạ, với ngân sách 500k, em gợi ý mẫu Porsche 992 GT3 RS giá 420k ạ."
- "Anh/chị có thích mẫu xe nào cụ thể không ạ?"

Hãy trả lời tự nhiên, bằng tiếng Việt!"""

    # =====================================
    # CHATBOT AI (DeepSeek - Fallback)
    # =====================================
    
    # DeepSeek API Configuration (Dự phòng nếu Gemini lỗi)
    DEEPSEEK_API_URL = "https://api.g4f.icu/v1"
    DEEPSEEK_API_KEY = "any-key-works"
    DEEPSEEK_MODEL = "gpt-3.5-turbo"
    
        # =====================================
    # RAG (Retrieval-Augmented Generation)
    # =====================================
    
    # Số lượng sản phẩm lấy từ database để gửi kèm prompt
    RAG_TOP_K = 5
    
    # Giới hạn độ dài mô tả sản phẩm (tránh token quá dài)
    RAG_MAX_DESCRIPTION_LENGTH = 300