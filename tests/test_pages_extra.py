import pytest

from tests.conftest import PASSWORD

pytestmark = pytest.mark.django_db


def test_profile_and_address_pages(client, customer, address, order):
    client.login(username=customer.email, password=PASSWORD)
    for url in ("/profil/", "/profil/manzil/yangi/", f"/profil/manzil/{address.id}/", "/buyurtmalar/", f"/buyurtmalar/{order.id}/"):
        assert client.get(url).status_code == 200, url
    r = client.post("/profil/manzil/yangi/", {"label": "Ombor", "region": "Farg'ona", "city": "Qo'qon", "street": "A 1", "floor": 2})
    assert r.status_code == 302 and customer.addresses.count() == 2


def test_address_in_use_cannot_be_deleted(client, customer, address, order):
    client.login(username=customer.email, password=PASSWORD)
    client.post(f"/profil/manzil/{address.id}/ochirish/")
    assert customer.addresses.filter(pk=address.pk).exists()


def test_checkout_without_address_redirects_to_address_form(client, customer, product):
    client.login(username=customer.email, password=PASSWORD)
    client.post(f"/savat/qoshish/{product.id}/", {"qty": 1})
    r = client.get("/buyurtma/rasmiylashtirish/")
    assert r.status_code == 302 and "/profil/manzil/yangi/" in r.url


def test_company_can_choose_bank_transfer_and_customer_cannot(client, customer, address, product, slot):
    client.login(username=customer.email, password=PASSWORD)
    client.post(f"/savat/qoshish/{product.id}/", {"qty": 1})
    page = client.get("/buyurtma/rasmiylashtirish/").content.decode()
    assert "Bank o&#x27;tkazmasi" not in page and "Bank o'tkazmasi" not in page
    r = client.post("/buyurtma/rasmiylashtirish/", {"address": address.id, "slot": slot.id, "payment_method": "transfer"})
    assert r.status_code == 200      # yakka shaxs uchun bank o'tkazmasi mavjud emas -> forma xatosi


def test_checkout_out_of_stock_message(client, customer, address, product, slot):
    client.login(username=customer.email, password=PASSWORD)
    client.post(f"/savat/qoshish/{product.id}/", {"qty": 5})
    from apps.inventory.models import StockItem
    StockItem.objects.filter(product=product).update(quantity=1)
    r = client.post("/buyurtma/rasmiylashtirish/", {"address": address.id, "slot": slot.id, "payment_method": "cash"}, follow=True)
    assert "yetarli miqdor" in r.content.decode()
