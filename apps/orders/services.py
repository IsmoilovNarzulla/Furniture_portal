from decimal import Decimal

from django.db import transaction

from apps.delivery.models import Delivery, DeliverySlot
from apps.delivery.services import quote_for
from apps.inventory import services as stock
from apps.inventory.services import OutOfStock  # noqa: F401  (tashqaridan import qilish uchun)

from .models import Order, OrderItem, OrderStatusLog


class SlotFull(Exception):
    pass


class EmptyCart(Exception):
    pass


@transaction.atomic
def create_order(user, lines, address, slot, with_assembly, payment_method, comment=""):
    """Buyurtma yaratadi. lines: [(product, qty)].

    Hammasi bitta tranzaksiyada: biror qadam muvaffaqiyatsiz bo'lsa, zahira ham,
    buyurtma ham bekor bo'ladi. Qoldiq qatori bloklanadi (ortiqcha sotishning oldi olinadi).
    """
    if not lines:
        raise EmptyCart("Savat bo'sh")
    if address.user_id != user.id:
        raise PermissionError("Manzil boshqa foydalanuvchiga tegishli")

    slot = DeliverySlot.objects.select_for_update().get(pk=slot.pk)
    if slot.booked_count() >= slot.capacity:
        raise SlotFull("Tanlangan vaqt oralig'i band")

    quote = quote_for(lines, address, with_assembly)
    order = Order.objects.create(
        user=user, address=address, status=Order.Status.NEW, payment_method=payment_method,
        delivery_fee=quote["fee"], comment=comment[:300],
    )
    goods = Decimal("0")
    for product, qty in lines:
        warehouse = stock.reserve(product, qty, order)          # OutOfStock -> tranzaksiya bekor
        OrderItem.objects.create(order=order, product=product, warehouse=warehouse, quantity=qty, unit_price=product.price)
        goods += product.price * qty

    order.goods_amount = goods
    order.total_amount = goods + quote["fee"]
    order.save(update_fields=["goods_amount", "total_amount"])
    Delivery.objects.create(order=order, slot=slot, with_assembly=with_assembly)
    OrderStatusLog.objects.create(order=order, old="", new=Order.Status.NEW, actor=user, note="Buyurtma yaratildi")
    return order
