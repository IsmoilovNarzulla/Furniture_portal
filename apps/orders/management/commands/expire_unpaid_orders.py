from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.orders.models import Order
from apps.orders.state import InvalidTransition, change_status


class Command(BaseCommand):
    help = "To'lanmagan onlayn buyurtmalarni bekor qiladi va ombor zahirasini bo'shatadi (cron bilan ishga tushiring)."

    def add_arguments(self, parser):
        parser.add_argument("--minutes", type=int, default=settings.UNPAID_ORDER_TTL_MINUTES)

    def handle(self, *args, **opts):
        limit = timezone.now() - timedelta(minutes=opts["minutes"])
        stale = Order.objects.filter(status=Order.Status.NEW, payment_method=Order.Payment.CARD, created_at__lt=limit)
        count = 0
        for order in stale:
            try:
                change_status(order, "cancelled", None, "To'lov muddati o'tdi")
                count += 1
            except InvalidTransition:
                pass
        self.stdout.write(self.style.SUCCESS(f"Bekor qilindi: {count}"))
