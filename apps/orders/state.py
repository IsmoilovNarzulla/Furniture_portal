"""Buyurtma holatlari mashinasi (diplom ishining 5-rasmi)."""
from django.db import transaction
from django.utils import timezone

from apps.core.notify import notify
from apps.inventory import services as stock

from .models import Order, OrderStatusLog

S = Order.Status

ALLOWED = {
    S.NEW: {S.PAID, S.CONFIRMED, S.CANCELLED},
    S.PAID: {S.CONFIRMED, S.CANCELLED},
    S.CONFIRMED: {S.PACKING, S.CANCELLED},
    S.PACKING: {S.SHIPPING},
    S.SHIPPING: {S.DELIVERED},
    S.DELIVERED: {S.RETURNED},
    S.CANCELLED: set(),
    S.RETURNED: set(),
}

MESSAGES = {
    S.PAID: "To'lov qabul qilindi.",
    S.CONFIRMED: "Buyurtmangiz tasdiqlandi.",
    S.PACKING: "Buyurtmangiz omborda yig'ilmoqda.",
    S.SHIPPING: "Buyurtmangiz yo'lda — kuryer yetkazib bermoqda.",
    S.DELIVERED: "Buyurtmangiz yetkazildi. Xaridingiz uchun rahmat!",
    S.CANCELLED: "Buyurtmangiz bekor qilindi.",
    S.RETURNED: "Buyurtmangiz qaytarildi.",
}


class InvalidTransition(Exception):
    pass


@transaction.atomic
def change_status(order, new_status, actor=None, note=""):
    """Faqat ruxsat etilgan o'tishlarni bajaradi; ombor zahirasini va jurnalni yuritadi."""
    order = Order.objects.select_for_update().get(pk=order.pk)
    new_status = S(new_status)
    if new_status not in ALLOWED[S(order.status)]:
        raise InvalidTransition(f"{order.status} -> {new_status.value} o'tishiga ruxsat yo'q")
    if new_status == S.CONFIRMED and order.is_card_unpaid:
        raise InvalidTransition("Onlayn to'lov kutilmoqda: to'lovsiz buyurtmani tasdiqlab bo'lmaydi")
    if new_status == S.SHIPPING and not getattr(order, "delivery", None):
        raise InvalidTransition("Yetkazib berish yozuvi mavjud emas")
    if new_status == S.SHIPPING and order.delivery.courier_id is None:
        raise InvalidTransition("Avval kuryer biriktirilishi kerak")

    old = order.status
    order.status = new_status
    order.save(update_fields=["status", "updated_at"])

    items = list(order.items.select_related("product", "warehouse"))
    delivery = getattr(order, "delivery", None)
    if new_status == S.CANCELLED:
        for it in items:
            stock.release(it.product, it.warehouse, it.quantity, order)
        if delivery:
            delivery.status = delivery.Status.CANCELLED
            delivery.save(update_fields=["status"])
    elif new_status == S.SHIPPING and delivery:
        delivery.status = delivery.Status.OUT
        delivery.save(update_fields=["status"])
    elif new_status == S.DELIVERED:
        for it in items:
            stock.ship(it.product, it.warehouse, it.quantity, order)
        if delivery:
            delivery.status = delivery.Status.DELIVERED
            delivery.delivered_at = timezone.now()
            delivery.save(update_fields=["status", "delivered_at"])
    elif new_status == S.RETURNED:
        for it in items:
            stock.restock(it.product, it.warehouse, it.quantity, order, actor=actor)

    OrderStatusLog.objects.create(order=order, old=old, new=new_status, actor=actor, note=note)
    if new_status in MESSAGES:
        transaction.on_commit(lambda: notify(order.user, f"Buyurtma №{order.number}", MESSAGES[new_status]))
    return order
