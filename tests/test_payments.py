import json

import pytest

from apps.orders.services import create_order
from apps.payments.services import build_signed, sign, start_payment

pytestmark = pytest.mark.django_db
URL = "/api/payments/webhook/"


@pytest.fixture
def card_order(customer, product, address, slot):
    return create_order(customer, [(product, 1)], address, slot, False, "card")


def post(client, payload, signature=None):
    raw, sig = build_signed(payload)
    return client.post(URL, data=raw, content_type="application/json", HTTP_X_SIGNATURE=signature if signature is not None else sig)


def payload(payment, status="success", amount=None):
    return {"provider": payment.provider, "transaction_id": payment.external_id, "status": status, "amount": str(amount or payment.amount)}


def test_bad_signature_rejected_and_order_untouched(client, card_order):
    pay = start_payment(card_order)
    r = post(client, payload(pay), signature="deadbeef")
    assert r.status_code == 403
    card_order.refresh_from_db()
    assert card_order.status == "new"


def test_missing_signature_rejected(client, card_order):
    pay = start_payment(card_order)
    r = client.post(URL, data=json.dumps(payload(pay)), content_type="application/json")
    assert r.status_code == 403


def test_success_marks_paid(client, card_order):
    pay = start_payment(card_order)
    assert post(client, payload(pay)).status_code == 200
    card_order.refresh_from_db(); pay.refresh_from_db()
    assert card_order.status == "paid" and pay.status == "success"


def test_duplicate_notification_is_idempotent(client, card_order):
    pay = start_payment(card_order)
    post(client, payload(pay))
    r = post(client, payload(pay))
    assert r.status_code == 200 and r.json()["result"] == "duplicate"
    assert card_order.logs.filter(new="paid").count() == 1


def test_amount_mismatch_fails_payment(client, card_order):
    pay = start_payment(card_order)
    r = post(client, payload(pay, amount=1))
    assert r.json()["result"] == "amount_mismatch"
    card_order.refresh_from_db(); pay.refresh_from_db()
    assert card_order.status == "new" and pay.status == "failed"


def test_failed_status(client, card_order):
    pay = start_payment(card_order)
    post(client, payload(pay, status="failed"))
    pay.refresh_from_db(); card_order.refresh_from_db()
    assert pay.status == "failed" and card_order.status == "new"


def test_unknown_transaction_404(client, db):
    r = post(client, {"provider": "demo", "transaction_id": "nope", "status": "success", "amount": "1"})
    assert r.status_code == 404


def test_sign_is_hmac_sha256_hex():
    assert len(sign(b"x")) == 64
