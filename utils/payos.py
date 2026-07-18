# utils/payos.py
from flask import current_app

from payos import PayOS

from payos.type import (
    PaymentData,
    ItemData
)


class PayOSUtil:

    @staticmethod
    def client():

        return PayOS(
            client_id=current_app.config[
                "PAYOS_CLIENT_ID"
            ],
            api_key=current_app.config[
                "PAYOS_API_KEY"
            ],
            checksum_key=current_app.config[
                "PAYOS_CHECKSUM_KEY"
            ]
        )

    @staticmethod
    def create_payment(
        order,
        amount
    ):

        payos = PayOSUtil.client()

        payment_data = PaymentData(
            orderCode=order.id,
            amount=int(amount),
            description=f"ORDER{order.id}",
            items=[
                ItemData(
                    name=f"ORDER{order.id}",
                    quantity=1,
                    price=int(amount)
                )
            ],
            returnUrl=current_app.config[
                "PAYOS_RETURN_URL"
            ],
            cancelUrl=current_app.config[
                "PAYOS_CANCEL_URL"
            ]
        )

        payment = payos.createPaymentLink(
            payment_data
        )

        return {
            "order_id": order.id,
            "checkout_url": payment.checkoutUrl,
            "qr_code": payment.qrCode
        }

    @staticmethod
    def verify_webhook(data):

        payos = PayOSUtil.client()

        verify = getattr(
            payos,
            "verifyPaymentWebhookData",
            None
        )

        if callable(verify):
            return verify(data)

        verify = getattr(
            payos,
            "verifyWebhook",
            None
        )

        if callable(verify):
            return verify(data)

        return True