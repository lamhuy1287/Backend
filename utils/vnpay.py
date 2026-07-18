# utils/vnpay.py
import hashlib
import hmac
from datetime import datetime, timedelta
from decimal import Decimal
from urllib.parse import quote_plus

from flask import current_app, request

class VNPayUtil:

    @staticmethod
    def create_payment(
        order,
        amount
    ):
        """Create VNPay payment URL for checkout."""

        vnp_amount = int(Decimal(amount) * 100)
        vnp_TxnRef = str(order.id)
        vnp_order_info = f"ORDER{order.id}"
        vnp_create_date = datetime.now().strftime("%Y%m%d%H%M%S")

        vnp_expire_date = (
            datetime.now() + timedelta(minutes=15)
        ).strftime("%Y%m%d%H%M%S")

        params = {
            "vnp_Version": "2.1.0",
            "vnp_Command": "pay",
            "vnp_TmnCode": current_app.config["VNPAY_TMN_CODE"],
            "vnp_Amount": str(vnp_amount),
            "vnp_CurrCode": "VND",
            "vnp_TxnRef": vnp_TxnRef,
            "vnp_OrderInfo": vnp_order_info,
            "vnp_OrderType": "other",
            "vnp_Locale": "vn",
            "vnp_ReturnUrl": current_app.config["VNPAY_RETURN_URL"],
            "vnp_CreateDate": vnp_create_date,
            "vnp_ExpireDate": vnp_expire_date,
            "vnp_IpAddr": request.remote_addr or "127.0.0.1"
        }

        sorted_params = sorted(params.items())
        query_string = "&".join(
            f"{quote_plus(str(k))}={quote_plus(str(v))}"
            for k, v in sorted_params
        )

        secure_hash = hmac.new(
            current_app.config["VNPAY_HASH_SECRET"].encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha512
        ).hexdigest()

        payment_url = (
            f"{current_app.config['VNPAY_URL']}?{query_string}"
            f"&vnp_SecureHashType=SHA512"
            f"&vnp_SecureHash={secure_hash}"
        )

        print("\n========== VNPAY URL ==========")
        print(payment_url)
        print("================================\n")

        return {
            "pay_url": payment_url
        }

    @staticmethod
    def verify_signature(data):
        if not data:
            return False

        if hasattr(data, "to_dict"):
            params = data.to_dict(flat=True)
        else:
            params = dict(data)

        secure_hash = params.pop("vnp_SecureHash", None)
        params.pop("vnp_SecureHashType", None)

        if not secure_hash:
            return False

        sorted_items = sorted(params.items())
        hash_data = "&".join(
            f"{quote_plus(str(k))}={quote_plus(str(v))}"
            for k, v in sorted_items
        )

        calculated = hmac.new(
            current_app.config["VNPAY_HASH_SECRET"].encode("utf-8"),
            hash_data.encode("utf-8"),
            hashlib.sha512
        ).hexdigest()

        return calculated.lower() == secure_hash.lower()
