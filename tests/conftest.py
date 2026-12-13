from datetime import time, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.accounts.models import Address, User
from apps.catalog.models import Category, Product
from apps.delivery.models import DeliverySlot, Tariff
from apps.inventory.models import StockItem, Warehouse

PASSWORD = "Test#Pass2026xx"


def make_user(email, role="customer", **kw):
    u = User(email=email, full_name=email.split("@")[0], role=role, **kw)
    u.set_password(PASSWORD)
    u.save()
    return u


@pytest.fixture
def warehouse(db):
    return Warehouse.objects.create(name="Test ombor", lat=Decimal("40.384200"), lon=Decimal("71.784300"))


@pytest.fixture
def category(db):
    return Category.objects.create(name="Stollar", slug="stollar")


@pytest.fixture
def product(category, warehouse):
    p = Product.objects.create(category=category, sku="T-1", name="Test stol", price=Decimal("1000000"), width_cm=140, depth_cm=70,
                               height_cm=75, weight_kg=Decimal("30"), assembly_required=True, material="LDSP", color="Oq")
    StockItem.objects.create(product=p, warehouse=warehouse, quantity=10)
    return p


@pytest.fixture
def product2(category, warehouse):
    p = Product.objects.create(category=category, sku="T-2", name="Test kreslo", price=Decimal("500000"), width_cm=60, depth_cm=60,
                               height_cm=100, weight_kg=Decimal("10"), assembly_required=False)
    StockItem.objects.create(product=p, warehouse=warehouse, quantity=3)
    return p


@pytest.fixture
def customer(db):
    return make_user("mijoz@test.uz")


@pytest.fixture
def other(db):
    return make_user("boshqa@test.uz")


@pytest.fixture
def manager(db):
    return make_user("menejer@test.uz", "manager", is_staff=True)


@pytest.fixture
def warehouse_user(db):
    return make_user("ombor@test.uz", "warehouse")


@pytest.fixture
def courier(db):
    return make_user("kuryer@test.uz", "courier")


@pytest.fixture
def address(customer):
    return Address.objects.create(user=customer, city="Farg'ona", street="Test ko'chasi 1", floor=4, has_lift=False,
                                  lat=Decimal("40.4"), lon=Decimal("71.8"))


@pytest.fixture
def slot(db):
    return DeliverySlot.objects.create(date=timezone.localdate() + timedelta(days=2), start_time=time(9), end_time=time(12), capacity=2)


@pytest.fixture
def tariff(db):
    return Tariff.objects.create()


@pytest.fixture
def order(customer, product, address, slot):
    from apps.orders.services import create_order
    return create_order(customer, [(product, 2)], address, slot, True, "cash")
