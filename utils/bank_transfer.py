# utils/bank_transfer.py
from decimal import Decimal
from urllib.parse import quote_plus

from flask import current_app


class BankTransferUtil:

    @staticmethod
    def create_payment(
        order,
        amount
    ):
        """Prepare bank transfer instructions for the checkout flow."""

        transfer_content = (
            f"ORDER{order.id}"
        )

        bank_name = current_app.config["BANK_NAME"]
        bank_bin = current_app.config["BANK_BIN"]
        account_number = current_app.config["BANK_ACCOUNT_NUMBER"]
        account_name = current_app.config["BANK_ACCOUNT_NAME"]

        qr_url = (
            "https://img.vietqr.io/image/"
            f"{bank_bin}-"
            f"{account_number}"
            f"-compact2.png"
            f"?amount={int(amount)}"
            f"&addInfo={quote_plus(transfer_content)}"
            f"&accountName={quote_plus(account_name)}"
        )

        return {
            "order_id": order.id,
            "payment_method": "bank_transfer",
            "amount": str(Decimal(amount)),
            "bank_name": current_app.config["BANK_NAME"],
            "bank_bin": current_app.config["BANK_BIN"],
            "account_number": current_app.config["BANK_ACCOUNT_NUMBER"],
            "account_name": current_app.config["BANK_ACCOUNT_NAME"],
            "transfer_content": transfer_content,
            "qr_url": qr_url
        }
