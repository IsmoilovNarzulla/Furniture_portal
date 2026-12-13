from django.db import transaction
from django.db.models import F

from .models import StockItem, StockMovement


class OutOfStock(Exception):
    def __init__(self, product):
        super().__init__(f"Omborda yetarli miqdor yo'q: {product.name}")
        self.product = product


def _log(product, warehouse, kind, qty, order=None, actor=None):
    StockMovement.objects.create(product=product, warehouse=warehouse, kind=kind, quantity=qty,
                                 order_id=getattr(order, "id", None), actor=actor)


@transaction.atomic
def reserve(product, qty, order=None):
    """Mavjud qoldiqdan `qty` ni zahiralaydi; qatorni bloklaydi. Ombor (warehouse) qaytariladi."""
    stock = (StockItem.objects.select_for_update()
             .filter(product=product, warehouse__is_active=True, quantity__gte=F("reserved") + qty)
             .order_by("warehouse_id").first())
    if stock is None:
        raise OutOfStock(product)
    StockItem.objects.filter(pk=stock.pk).update(reserved=F("reserved") + qty)
    _log(product, stock.warehouse, StockMovement.Kind.RESERVE, qty, order)
    return stock.warehouse


@transaction.atomic
def release(product, warehouse, qty, order=None):
    stock = StockItem.objects.select_for_update().get(product=product, warehouse=warehouse)
    StockItem.objects.filter(pk=stock.pk).update(reserved=F("reserved") - qty)
    _log(product, warehouse, StockMovement.Kind.RELEASE, qty, order)


@transaction.atomic
def ship(product, warehouse, qty, order=None):
    """Yetkazilganda: jismoniy qoldiq ham, zahira ham kamayadi."""
    stock = StockItem.objects.select_for_update().get(product=product, warehouse=warehouse)
    StockItem.objects.filter(pk=stock.pk).update(quantity=F("quantity") - qty, reserved=F("reserved") - qty)
    _log(product, warehouse, StockMovement.Kind.SHIPMENT, -qty, order)


@transaction.atomic
def restock(product, warehouse, qty, order=None, kind=StockMovement.Kind.RETURN, actor=None):
    stock, _ = StockItem.objects.select_for_update().get_or_create(product=product, warehouse=warehouse)
    StockItem.objects.filter(pk=stock.pk).update(quantity=F("quantity") + qty)
    _log(product, warehouse, kind, qty, order, actor)
