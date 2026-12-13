import hashlib
import hmac
import json
import uuid
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import transaction

from apps.orders.state import InvalidTransition, change_status

from .models import Payment


def sign(raw_body: bytes, secret: str | None = None) -> str:
    return hmac.new((secret or settings.PAYMENT_SECRET).encode(), raw_body, hashlib.sha256).hexdigest()


def verify_signature(raw_body: bytes, signature: str, secret: str | None = None) -> bool:
    return hmac.compare_digest(sign(raw_body, secret), signature or "")   # vaqt hujumlaridan himoya


def start_payment(order, provider="demo"):
    return Payment.objects.create(order=order, provider=provider, external_id=uuid.uuid4().hex, amount=order.total_amount)


def process_notification(data: dict) -> str:
    """To'lov tizimidan kelgan bildirishnomani qayta ishlaydi (idempotent).

    data: {"provider", "transaction_id", "status": "success"|"failed", "amount"}
    Qaytaradi: "ok" | "duplicate" | "amount_mismatch" | "not_found".
    """
    with transaction.atomic():
        try:
            payment = Payment.objects.select_for_update().get(provider=data["provider"], external_id=data["transaction_id"])
        except (Payment.DoesNotExist, KeyError):
            return "not_found"
        if payment.status != Payment.Status.PENDING:
            return "duplicate"                    # takror xabar natijani o'zgartirmaydi
        try:
            amount = Decimal(str(data.get("amount")))
        except InvalidOperation:
            return "amount_mismatch"
        if data.get("status") == "success":
            if amount != payment.amount:
                payment.status = Payment.Status.FAILED
                payment.save(update_fields=["status"])
                return "amount_mismatch"
            payment.status = Payment.Status.SUCCESS
            payment.save(update_fields=["status"])
            try:
                change_status(payment.order, "paid", actor=None, note=f"To'lov: {payment.provider}")
            except InvalidTransition:
                pass                              # buyurtma allaqachon bekor qilingan bo'lishi mumkin
        else:
            payment.status = Payment.Status.FAILED
            payment.save(update_fields=["status"])
    return "ok"


def build_signed(payload: dict):
    raw = json.dumps(payload, separators=(",", ":")).encode()
    return raw, sign(raw)
