from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.inventory.models import StockItem
from apps.orders.models import Order
from apps.orders.services import EmptyCart, OutOfStock, SlotFull, create_order
from apps.orders.state import InvalidTransition, change_status

pytestmark = pytest.mark.django_db


def stock_of(product):
    s = StockItem.objects.get(product=product)
    s.refresh_from_db()
    return s


def test_create_order_totals_and_reservation(customer, product, product2, address, slot):
    order = create_order(customer, [(product, 2), (product2, 1)], address, slot, True, "cash")
    assert order.status == "new"
    assert order.goods_amount == Decimal("2500000")
    assert order.total_amount == order.goods_amount + order.delivery_fee
    assert stock_of(product).reserved == 2 and stock_of(product2).reserved == 1
    assert order.delivery.slot == slot and order.delivery.with_assembly
    assert order.logs.count() == 1
    # 2 ta stol (yig'iladi): vazn 2*30+10=70 kg; qavat 4 liftsiz; 2 ta yig'ish
    assert order.delivery_fee > Decimal("100000")


def test_assembly_fee_only_when_selected(customer, product, address, slot):
    with_asm = create_order(customer, [(product, 1)], address, slot, True, "cash")
    without = create_order(customer, [(product, 1)], address, slot, False, "cash")
    assert with_asm.delivery_fee - without.delivery_fee == Decimal("40000")


def test_cannot_oversell_and_rolls_back(customer, product, product2, address, slot):
    with pytest.raises(OutOfStock):
        create_order(customer, [(product, 1), (product2, 99)], address, slot, False, "cash")
    assert Order.objects.count() == 0
    assert stock_of(product).reserved == 0          # birinchi pozitsiya zahirasi ham qaytarildi


def test_empty_cart_rejected(customer, address, slot):
    with pytest.raises(EmptyCart):
        create_order(customer, [], address, slot, False, "cash")


def test_slot_capacity(customer, product, address, slot):
    create_order(customer, [(product, 1)], address, slot, False, "cash")
    create_order(customer, [(product, 1)], address, slot, False, "cash")
    with pytest.raises(SlotFull):
        create_order(customer, [(product, 1)], address, slot, False, "cash")


def test_cancelled_order_frees_slot_and_stock(order, product):
    change_status(order, "cancelled", order.user)
    assert stock_of(product).reserved == 0
    assert order.delivery.slot.booked_count() == 0


def test_cannot_use_foreign_address(other, product, address, slot):
    with pytest.raises(PermissionError):
        create_order(other, [(product, 1)], address, slot, False, "cash")


def test_price_snapshot_survives_price_change(order, product):
    product.price = Decimal("9999999")
    product.save()
    assert order.items.get().unit_price == Decimal("1000000")


def test_full_lifecycle_commits_stock(order, product, courier):
    from apps.delivery.models import Delivery
    change_status(order, "confirmed")
    change_status(order, "packing")
    with pytest.raises(InvalidTransition):               # kuryer biriktirilmagan
        change_status(order, "shipping")
    Delivery.objects.filter(order=order).update(courier=courier)
    order.refresh_from_db()
    change_status(order, "shipping", courier)
    change_status(order, "delivered", courier)
    s = stock_of(product)
    assert (s.quantity, s.reserved) == (8, 0)            # 10 - 2 jismonan chiqdi
    order.refresh_from_db()
    assert order.delivery.status == "delivered" and order.delivery.delivered_at


def test_return_restocks(order, product, courier):
    from apps.delivery.models import Delivery
    Delivery.objects.filter(order=order).update(courier=courier)
    for st in ("confirmed", "packing", "shipping", "delivered", "returned"):
        change_status(order, st)
    s = stock_of(product)
    assert (s.quantity, s.reserved) == (10, 0)


@pytest.mark.parametrize("bad", ["delivered", "shipping", "packing", "returned", "new"])
def test_invalid_transitions_from_new(order, bad):
    with pytest.raises(InvalidTransition):
        change_status(order, bad)


def test_final_states_are_final(order):
    change_status(order, "cancelled")
    with pytest.raises(InvalidTransition):
        change_status(order, "confirmed")


def test_card_order_cannot_be_confirmed_before_payment(customer, product, address, slot):
    o = create_order(customer, [(product, 1)], address, slot, False, "card")
    with pytest.raises(InvalidTransition):
        change_status(o, "confirmed")
    change_status(o, "paid")
    change_status(o, "confirmed")


def test_expire_unpaid_orders_command(customer, product, address, slot):
    from django.core.management import call_command
    o = create_order(customer, [(product, 1)], address, slot, False, "card")
    Order.objects.filter(pk=o.pk).update(created_at=timezone.now() - timedelta(hours=3))
    call_command("expire_unpaid_orders", "--minutes", "60")
    o.refresh_from_db()
    assert o.status == "cancelled" and stock_of(product).reserved == 0
