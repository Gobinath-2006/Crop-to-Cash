from dataclasses import dataclass
from decimal import Decimal
import hashlib
import hmac
import uuid

import httpx

from app.core.config import get_settings


@dataclass
class RazorpayOrderResult:
    provider_order_id: str
    amount_paise: int
    currency: str
    key_id: str
    is_demo_mode: bool
    message: str


class RazorpayService:
    """Server-side Razorpay order creation and HMAC-SHA256 signature verification."""

    def __init__(self):
        self.settings = get_settings()

    @property
    def is_live_test_configured(self) -> bool:
        return bool(self.settings.RAZORPAY_KEY_ID and self.settings.RAZORPAY_KEY_SECRET)

    async def create_order(self, amount_inr: Decimal, receipt: str) -> RazorpayOrderResult:
        amount_paise = int((amount_inr * 100).quantize(Decimal("1")))
        if not self.is_live_test_configured:
            if not self.settings.is_development:
                raise RuntimeError("Razorpay credentials are missing in non-development mode.")
            demo_order_id = f"order_demo_{uuid.uuid4().hex[:14]}"
            return RazorpayOrderResult(
                provider_order_id=demo_order_id,
                amount_paise=amount_paise,
                currency="INR",
                key_id="rzp_test_demo_unconfigured",
                is_demo_mode=True,
                message="Razorpay test credentials not configured; created clearly labelled demo payment order.",
            )

        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                "https://api.razorpay.com/v1/orders",
                auth=(self.settings.RAZORPAY_KEY_ID, self.settings.RAZORPAY_KEY_SECRET),
                json={
                    "amount": amount_paise,
                    "currency": "INR",
                    "receipt": receipt[:40],
                    "payment_capture": 1,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return RazorpayOrderResult(
                provider_order_id=data["id"],
                amount_paise=data["amount"],
                currency=data.get("currency", "INR"),
                key_id=self.settings.RAZORPAY_KEY_ID,
                is_demo_mode=False,
                message="Razorpay test order created.",
            )

    def verify_payment_signature(
        self, provider_order_id: str, provider_payment_id: str, signature: str, is_demo_mode: bool = False
    ) -> bool:
        secret = self.settings.RAZORPAY_KEY_SECRET
        if not secret:
            if is_demo_mode and self.settings.is_development:
                # In dev demo fallback, verify deterministic HMAC with dev test secret
                secret = "dev_demo_razorpay_secret"
            else:
                return False

        msg = f"{provider_order_id}|{provider_payment_id}".encode("utf-8")
        expected = hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)

    def verify_webhook_signature(self, raw_body: bytes, signature: str) -> bool:
        secret = self.settings.RAZORPAY_WEBHOOK_SECRET
        if not secret:
            if self.settings.is_development:
                secret = "dev_demo_webhook_secret"
            else:
                return False
        expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)
