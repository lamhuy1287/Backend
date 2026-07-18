# utils/momo.py
import hashlib
import hmac
import json
import time
import requests
from decimal import Decimal, InvalidOperation
from flask import current_app


class MomoUtil:

    @staticmethod
    def create_payment(order, amount):
        """
        Tạo thanh toán MoMo trên môi trường Sandbox
        
        Args:
            order: Order object (có thuộc tính id)
            amount: Số tiền thanh toán (int, float, hoặc Decimal)
            
        Returns:
            dict: {
                'order_id': int,
                'momo_order_id': str,
                'pay_url': str
            }
        """
        
        # ==================== 1. LẤY CẤU HÌNH ====================
        partner_code = current_app.config.get("MOMO_PARTNER_CODE")
        access_key = current_app.config.get("MOMO_ACCESS_KEY")
        secret_key = current_app.config.get("MOMO_SECRET_KEY")
        return_url = current_app.config.get("MOMO_RETURN_URL")
        notify_url = current_app.config.get("MOMO_NOTIFY_URL")
        
        # Kiểm tra cấu hình bắt buộc
        if not partner_code or not access_key or not secret_key:
            raise RuntimeError(
                "Thiếu cấu hình MoMo: MOMO_PARTNER_CODE, MOMO_ACCESS_KEY, MOMO_SECRET_KEY"
            )
        
        if not return_url:
            raise RuntimeError("Thiếu cấu hình MoMo: MOMO_RETURN_URL")
        
        if not notify_url:
            current_app.logger.warning("MOMO_NOTIFY_URL không được cấu hình, sẽ dùng MOMO_RETURN_URL")
            notify_url = return_url
        
        # ==================== 2. KIỂM TRA SỐ TIỀN ====================
        try:
            amount_decimal = Decimal(str(amount))
            if amount_decimal % 1 != 0:
                raise ValueError("Số tiền phải là số nguyên (VND)")
            amount_str = str(int(amount_decimal))
        except (InvalidOperation, TypeError, ValueError) as e:
            raise ValueError(f"Số tiền không hợp lệ: {amount}") from e
        
        # ==================== 3. TẠO REQUEST ID ====================
        timestamp = int(time.time())
        request_id = f"{order.id}-{timestamp}"
        order_id = request_id
        
        # ==================== 4. TẠO NỘI DUNG ĐƠN HÀNG ====================
        order_info = f"Thanh toan don hang #{order.id}"
        extra_data = ""
        
        # ==================== 5. TẠO SIGNATURE ====================
        raw_signature = (
            f"accessKey={access_key}"
            f"&amount={amount_str}"
            f"&extraData={extra_data}"
            f"&ipnUrl={notify_url}"
            f"&orderId={order_id}"
            f"&orderInfo={order_info}"
            f"&partnerCode={partner_code}"
            f"&redirectUrl={return_url}"
            f"&requestId={request_id}"
            f"&requestType=captureWallet"
        )
        
        signature = hmac.new(
            secret_key.encode("utf-8"),
            raw_signature.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        
        # ==================== 6. TẠO PAYLOAD ====================
        payload = {
            "partnerCode": partner_code,
            "accessKey": access_key,
            "requestId": request_id,
            "amount": amount_str,
            "orderId": order_id,
            "orderInfo": order_info,
            "redirectUrl": return_url,
            "ipnUrl": notify_url,
            "extraData": extra_data,
            "requestType": "captureWallet",
            "signature": signature,
            "lang": "vi"
        }
        
        # Log request
        current_app.logger.info("========== MOMO REQUEST ==========")
        current_app.logger.info(json.dumps(payload, indent=4, ensure_ascii=False))
        current_app.logger.info("==================================")
        
        # ==================== 7. GỬI REQUEST ====================
        endpoint = "https://test-payment.momo.vn/v2/gateway/api/create"
        
        try:
            response = requests.post(
                endpoint,
                json=payload,
                timeout=30,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            momo_response = response.json()
            
            # Log response
            current_app.logger.info("========== MOMO RESPONSE ==========")
            current_app.logger.info(json.dumps(momo_response, indent=4, ensure_ascii=False))
            current_app.logger.info("===================================")
            
        except requests.exceptions.Timeout:
            raise RuntimeError("Kết nối MoMo bị timeout sau 30 giây")
        except requests.exceptions.ConnectionError:
            raise RuntimeError("Không thể kết nối đến MoMo, kiểm tra network")
        except requests.exceptions.HTTPError as e:
            raise RuntimeError(f"MoMo HTTP error: {e.response.status_code} - {e.response.text}")
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Lỗi khi gọi MoMo API: {str(e)}")
        
        # ==================== 8. KIỂM TRA KẾT QUẢ ====================
        result_code = momo_response.get("resultCode")
        
        if result_code != 0:
            error_message = momo_response.get("message", "Lỗi không xác định")
            current_app.logger.error(f"MoMo trả về lỗi: code={result_code}, message={error_message}")
            raise RuntimeError(f"MoMo lỗi: {error_message} (code: {result_code})")
        
        pay_url = momo_response.get("payUrl")
        if not pay_url:
            current_app.logger.error(f"MoMo response không có payUrl: {momo_response}")
            raise RuntimeError("MoMo không trả về payUrl")
        
        # ==================== 9. TRẢ VỀ KẾT QUẢ ====================
        return {
            "order_id": order.id,
            "momo_order_id": order_id,
            "pay_url": pay_url
        }