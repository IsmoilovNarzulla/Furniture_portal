import pytest
from django.core.cache import cache

from apps.orders.models import Order
from tests.conftest import PASSWORD, make_user

pytestmark = pytest.mark.django_db


def login(client, user):
    assert client.login(username=user.email, password=PASSWORD)


def test_public_pages_render(client, product):
    for url in ("/", "/katalog/", f"/katalog/{product.slug}/", "/savat/", "/profil/kirish/", "/profil/royxatdan-otish/", "/katalog/?q=stol&sort=price&in_stock=1"):
        assert client.get(url).status_code == 200, url


def test_cart_flow(client, product):
    r = client.post(f"/savat/qoshish/{product.id}/", {"qty": 3}, follow=True)
    assert "Test stol" in r.content.decode()
    client.post(f"/savat/yangilash/{product.id}/", {"qty": 5})
    assert client.session["cart"][str(product.id)] == 5
    client.post(f"/savat/olib-tashlash/{product.id}/")
    assert client.session["cart"] == {}


def test_checkout_requires_login(client, product):
    r = client.get("/buyurtma/rasmiylashtirish/")
    assert r.status_code == 302 and "/profil/kirish/" in r.url


def test_full_purchase_flow_with_demo_payment(client, customer, address, product, slot, manager, warehouse_user, courier):
    login(client, customer)
    client.post(f"/savat/qoshish/{product.id}/", {"qty": 2})
    page = client.get("/buyurtma/rasmiylashtirish/")
    assert page.status_code == 200
    r = client.post("/buyurtma/rasmiylashtirish/", {"address": address.id, "slot": slot.id, "with_assembly": "on", "payment_method": "card", "comment": "Tezroq"})
    assert r.status_code == 302 and "/tolov/" in r.url
    order = Order.objects.get()
    assert order.status == "new" and client.session["cart"] == {}
    pay = order.payments.get()
    # sinov shlyuzida to'lash
    client.post(f"/tolov/{pay.id}/natija/", {"result": "success"})
    order.refresh_from_db()
    assert order.status == "paid"
    # menejer tasdiqlaydi va kuryer biriktiradi
    from apps.delivery.models import Delivery
    client.logout(); login(client, manager)
    assert client.get("/menejer/").status_code == 200
    assert client.get(f"/menejer/buyurtma/{order.id}/").status_code == 200
    client.post(f"/menejer/buyurtma/{order.id}/confirm/")
    client.post(f"/menejer/buyurtma/{order.id}/assign/", {"courier": courier.id})
    assert Delivery.objects.get(order=order).courier == courier
    # omborchi
    client.logout(); login(client, warehouse_user)
    assert client.get("/ombor/").status_code == 200
    client.post(f"/ombor/buyurtma/{order.id}/start-packing/")
    client.post(f"/ombor/buyurtma/{order.id}/handover/")
    # kuryer
    client.logout(); login(client, courier)
    assert client.get("/kuryer/").status_code == 200
    d = Delivery.objects.get(order=order)
    client.post(f"/kuryer/{d.id}/yetkazildi/")
    order.refresh_from_db()
    assert order.status == "delivered"
    # mijoz hujjatlarni ko'ra oladi
    client.logout(); login(client, customer)
    assert client.get(f"/hisob-faktura/{order.id}/").status_code == 200
    assert client.get(f"/dalolatnoma/{order.id}/").status_code == 200
    assert client.get(f"/buyurtmalar/{order.id}/").status_code == 200


def test_manager_reports_page(client, manager, order):
    login(client, manager)
    assert client.get("/menejer/hisobotlar/").status_code == 200


# ----------------------------------------------------------- xavfsizlik / ruxsatlar
@pytest.mark.parametrize("url", ["/menejer/", "/ombor/", "/kuryer/", "/menejer/hisobotlar/"])
def test_staff_panels_forbidden_for_customer(client, customer, url):
    login(client, customer)
    assert client.get(url).status_code == 403


@pytest.mark.parametrize("url", ["/menejer/", "/ombor/", "/kuryer/", "/buyurtmalar/", "/profil/"])
def test_panels_redirect_anonymous(client, url):
    r = client.get(url)
    assert r.status_code == 302 and "/profil/kirish/" in r.url


def test_customer_cannot_view_other_customers_order_or_documents(client, order, other):
    login(client, other)
    assert client.get(f"/buyurtmalar/{order.id}/").status_code == 403
    assert client.get(f"/hisob-faktura/{order.id}/").status_code == 403
    assert client.post(f"/buyurtmalar/{order.id}/bekor/").status_code == 403


def test_customer_cannot_use_manager_actions(client, order, customer):
    login(client, customer)
    assert client.post(f"/menejer/buyurtma/{order.id}/confirm/").status_code == 403
    order.refresh_from_db()
    assert order.status == "new"


def test_actions_require_post(client, manager, order):
    login(client, manager)
    assert client.get(f"/menejer/buyurtma/{order.id}/confirm/").status_code == 405


def test_csrf_enforced_on_state_changing_views(db, product):
    from django.test import Client
    c = Client(enforce_csrf_checks=True)
    assert c.post(f"/savat/qoshish/{product.id}/", {"qty": 1}).status_code == 403


def test_register_and_validation(client, db):
    bad = client.post("/profil/royxatdan-otish/", {"full_name": "A", "email": "a@b.uz", "password1": "12345678", "password2": "12345678", "consent": "on"})
    assert bad.status_code == 200 and not bad.context["user"].is_authenticated
    ok = client.post("/profil/royxatdan-otish/", {"full_name": "Ali Valiyev", "email": "ali@test.uz", "phone": "+998901112233",
                                                  "password1": "Xavfsiz#Parol2026", "password2": "Xavfsiz#Parol2026", "consent": "on"})
    assert ok.status_code == 302
    from apps.accounts.models import User
    u = User.objects.get(email="ali@test.uz")
    assert u.role == "customer" and u.password.startswith(("argon2", "pbkdf2")) and u.password != "Xavfsiz#Parol2026"


def test_register_requires_consent_and_company_fields(client, db):
    r = client.post("/profil/royxatdan-otish/", {"full_name": "A B", "email": "c@d.uz", "password1": "Xavfsiz#Parol2026", "password2": "Xavfsiz#Parol2026"})
    assert r.status_code == 200
    r = client.post("/profil/royxatdan-otish/", {"full_name": "A B", "email": "c@d.uz", "is_company": "on", "consent": "on",
                                                 "password1": "Xavfsiz#Parol2026", "password2": "Xavfsiz#Parol2026"})
    assert r.status_code == 200      # tashkilot nomi va STIR yo'q


def test_register_creates_company_profile(client, db):
    client.post("/profil/royxatdan-otish/", {"full_name": "Firma", "email": "f@d.uz", "is_company": "on", "company_name": "XYZ MChJ", "stir": "123456789",
                                             "consent": "on", "password1": "Xavfsiz#Parol2026", "password2": "Xavfsiz#Parol2026"})
    from apps.accounts.models import User
    assert User.objects.get(email="f@d.uz").company.stir == "123456789"


def test_login_rate_limit(client, customer):
    cache.clear()
    for _ in range(5):
        r = client.post("/profil/kirish/", {"username": customer.email, "password": "xato-parol"})
        assert r.status_code == 200
    r = client.post("/profil/kirish/", {"username": customer.email, "password": PASSWORD})   # to'g'ri parol ham bloklanadi
    assert r.status_code == 429
    cache.clear()


def test_demo_gateway_disabled_when_flag_off(client, customer, order, settings):
    from apps.payments.services import start_payment
    pay = start_payment(order)
    settings.ENABLE_DEMO_GATEWAY = False
    login(client, customer)
    assert client.get(f"/tolov/{pay.id}/").status_code == 404
    assert client.post(f"/tolov/{pay.id}/natija/", {"result": "success"}).status_code == 404


def test_cannot_pay_foreign_payment(client, order, other):
    from apps.payments.services import start_payment
    pay = start_payment(order)
    login(client, other)
    assert client.get(f"/tolov/{pay.id}/").status_code == 404


def test_return_window(client, order, customer, courier):
    from datetime import timedelta
    from django.utils import timezone
    from apps.delivery.models import Delivery
    from apps.orders.state import change_status
    Delivery.objects.filter(order=order).update(courier=courier)
    for st in ("confirmed", "packing", "shipping", "delivered"):
        change_status(order, st)
    Delivery.objects.filter(order=order).update(delivered_at=timezone.now() - timedelta(days=20))
    login(client, customer)
    client.post(f"/buyurtmalar/{order.id}/qaytarish/")
    order.refresh_from_db()
    assert order.status == "delivered"          # 14 kundan o'tgan — qaytarilmaydi
    Delivery.objects.filter(order=order).update(delivered_at=timezone.now() - timedelta(days=2))
    client.post(f"/buyurtmalar/{order.id}/qaytarish/")
    order.refresh_from_db()
    assert order.status == "returned"
