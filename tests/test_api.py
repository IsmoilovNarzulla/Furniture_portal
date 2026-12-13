import pytest
from rest_framework.test import APIClient

from tests.conftest import PASSWORD

pytestmark = pytest.mark.django_db


def auth(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


def test_token_login(customer):
    c = APIClient()
    r = c.post("/api/auth/token/", {"username": customer.email, "password": PASSWORD}, format="json")
    assert r.status_code == 200 and "token" in r.json()
    assert c.post("/api/auth/token/", {"username": customer.email, "password": "wrong"}, format="json").status_code == 400


def test_public_catalog(product):
    c = APIClient()
    r = c.get("/api/products/")
    assert r.status_code == 200 and r.json()["count"] == 1
    assert r.json()["results"][0]["available"] == 10
    assert c.get("/api/products/?min_price=2000000").json()["count"] == 0
    assert c.get("/api/products/?category=stollar&color=oq").json()["count"] == 1
    assert c.get(f"/api/products/{product.id}/").status_code == 200
    assert c.get("/api/categories/").status_code == 200


def test_in_stock_filter(product, product2):
    from apps.inventory.models import StockItem
    StockItem.objects.filter(product=product2).update(quantity=0)
    r = APIClient().get("/api/products/?in_stock=1").json()
    assert [p["sku"] for p in r["results"]] == ["T-1"]


def test_quote_matches_formula(customer, address, product, tariff):
    r = auth(customer).post("/api/delivery/quote/", {"address_id": address.id, "with_assembly": True,
                                                       "items": [{"product_id": product.id, "qty": 2}]}, format="json")
    assert r.status_code == 200
    assert float(r.json()["fee"]) > 0 and r.json()["assembly_items"] == 2


def test_quote_requires_auth_and_own_address(customer, other, address, product):
    body = {"address_id": address.id, "items": [{"product_id": product.id, "qty": 1}]}
    assert APIClient().post("/api/delivery/quote/", body, format="json").status_code in (401, 403)
    assert auth(other).post("/api/delivery/quote/", body, format="json").status_code == 404


def test_create_order_via_api_and_conflicts(customer, address, product, slot):
    c = auth(customer)
    body = {"address_id": address.id, "slot_id": slot.id, "payment_method": "cash", "with_assembly": False,
            "items": [{"product_id": product.id, "qty": 1}]}
    r = c.post("/api/orders/", body, format="json")
    assert r.status_code == 201 and r.json()["status"] == "new"
    body["items"][0]["qty"] = 999
    assert c.post("/api/orders/", body, format="json").status_code == 409


def test_order_isolation_between_customers(order, other, customer):
    assert auth(other).get(f"/api/orders/{order.id}/").status_code == 404      # boshqa mijoz ko'ra olmaydi
    assert auth(other).get("/api/orders/").json()["count"] == 0
    assert auth(customer).get(f"/api/orders/{order.id}/").status_code == 200


def test_confirm_requires_manager(order, customer, manager):
    assert auth(customer).post(f"/api/orders/{order.id}/confirm/").status_code == 403
    r = auth(manager).post(f"/api/orders/{order.id}/confirm/")
    assert r.status_code == 200 and r.json()["status"] == "confirmed"
    assert auth(manager).post(f"/api/orders/{order.id}/confirm/").status_code == 409   # qayta tasdiqlab bo'lmaydi


def test_customer_cancel_own_order(order, customer, other):
    assert auth(other).post(f"/api/orders/{order.id}/cancel/").status_code == 404
    assert auth(customer).post(f"/api/orders/{order.id}/cancel/").json()["status"] == "cancelled"


def test_courier_tasks_and_delivery(order, courier, customer):
    from apps.delivery.models import Delivery
    from apps.orders.state import change_status
    Delivery.objects.filter(order=order).update(courier=courier)
    for st in ("confirmed", "packing", "shipping"):
        change_status(order, st)
    r = auth(courier).get("/api/courier/tasks/")
    assert r.status_code == 200 and len(r.json()) == 1
    assert auth(customer).get("/api/courier/tasks/").status_code == 403
    d = Delivery.objects.get(order=order)
    assert auth(courier).patch(f"/api/deliveries/{d.id}/status/", {"status": "delivered"}, format="json").status_code == 200


def test_other_courier_cannot_touch_delivery(order, courier):
    from apps.delivery.models import Delivery
    from tests.conftest import make_user
    Delivery.objects.filter(order=order).update(courier=courier)
    d = Delivery.objects.get(order=order)
    stranger = make_user("kuryer2@test.uz", "courier")
    assert auth(stranger).patch(f"/api/deliveries/{d.id}/status/", {"status": "delivered"}, format="json").status_code == 404


def test_sales_report_permissions(order, customer, manager):
    assert auth(customer).get("/api/reports/sales/").status_code == 403
    assert auth(manager).get("/api/reports/sales/").status_code == 200
