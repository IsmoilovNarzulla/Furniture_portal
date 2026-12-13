"""Ikki mijoz bir vaqtda oxirgi mahsulotni buyurtma qilsa, faqat bittasi muvaffaqiyatli bo'lishi kerak.

Haqiqiy qator bloklash (SELECT ... FOR UPDATE) faqat PostgreSQL da ishlaydi, shuning uchun test boshqa bazalarda o'tkazib yuboriladi.
"""
import threading
from datetime import time, timedelta
from decimal import Decimal

import pytest
from django.db import connection, connections
from django.utils import timezone

from apps.accounts.models import Address
from apps.delivery.models import DeliverySlot
from apps.inventory.models import StockItem
from apps.orders.models import Order
from apps.orders.services import OutOfStock, SlotFull, create_order
from tests.conftest import make_user

pytestmark = pytest.mark.skipif(connection.vendor != "postgresql", reason="Qator bloklash testi faqat PostgreSQL uchun")


@pytest.mark.django_db(transaction=True)
def test_last_item_is_sold_once(product, warehouse):
    StockItem.objects.filter(product=product).update(quantity=1)
    slot = DeliverySlot.objects.create(date=timezone.localdate() + timedelta(days=3), start_time=time(9), end_time=time(12), capacity=10)
    users = [make_user(f"c{i}@t.uz") for i in range(6)]
    addrs = [Address.objects.create(user=u, city="F", street="x", floor=1, has_lift=True) for u in users]
    results, barrier = [], threading.Barrier(len(users))

    def worker(user, addr):
        try:
            barrier.wait()
            create_order(user, [(product, 1)], addr, slot, False, "cash")
            results.append("ok")
        except (OutOfStock, SlotFull):
            results.append("fail")
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker, args=(u, a)) for u, a in zip(users, addrs)]
    [t.start() for t in threads]
    [t.join() for t in threads]

    assert results.count("ok") == 1 and results.count("fail") == len(users) - 1
    assert Order.objects.count() == 1
    s = StockItem.objects.get(product=product)
    assert (s.quantity, s.reserved) == (1, 1)
