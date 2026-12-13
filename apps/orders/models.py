from django.conf import settings
from django.db import models
from django.db.models import Q


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Yangi"
        PAID = "paid", "To'langan"
        CONFIRMED = "confirmed", "Tasdiqlangan"
        PACKING = "packing", "Yig'ilmoqda"
        SHIPPING = "shipping", "Yo'lda"
        DELIVERED = "delivered", "Yetkazildi"
        CANCELLED = "cancelled", "Bekor qilindi"
        RETURNED = "returned", "Qaytarildi"

    class Payment(models.TextChoices):
        CARD = "card", "Onlayn (karta)"
        CASH = "cash", "Naqd pul (qabul qilganda)"
        TRANSFER = "transfer", "Bank o'tkazmasi (hisob-faktura)"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    address = models.ForeignKey("accounts.Address", on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW, db_index=True)
    payment_method = models.CharField(max_length=20, choices=Payment.choices, default=Payment.CARD)
    goods_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    delivery_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    comment = models.CharField("Izoh", max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Buyurtma"
        verbose_name_plural = "Buyurtmalar"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "-created_at"])]
        constraints = [
            models.CheckConstraint(condition=Q(total_amount__gte=0), name="order_total_nonneg"),
            models.CheckConstraint(condition=Q(delivery_fee__gte=0), name="order_fee_nonneg"),
        ]

    def __str__(self):
        return f"Buyurtma №{self.pk}"

    @property
    def number(self):
        return f"{self.pk:06d}"

    @property
    def is_card_unpaid(self):
        return self.payment_method == self.Payment.CARD and self.status == self.Status.NEW


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT, related_name="order_items")
    warehouse = models.ForeignKey("inventory.Warehouse", on_delete=models.PROTECT, related_name="+")
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)   # buyurtma paytidagi narx (snapshot)

    class Meta:
        verbose_name = "Buyurtma qatori"
        verbose_name_plural = "Buyurtma qatorlari"
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name="orderitem_qty_positive"),
            models.CheckConstraint(condition=Q(unit_price__gt=0), name="orderitem_price_positive"),
        ]

    @property
    def line_total(self):
        return self.unit_price * self.quantity


class OrderStatusLog(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="logs")
    old = models.CharField(max_length=20, blank=True)
    new = models.CharField(max_length=20)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    note = models.CharField(max_length=250, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Holat jurnali"
        verbose_name_plural = "Holat jurnali"
        ordering = ["created_at", "id"]
