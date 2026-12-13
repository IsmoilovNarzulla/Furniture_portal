from django.db import models
from django.db.models import F, Q


class Warehouse(models.Model):
    name = models.CharField("Nomi", max_length=120)
    address = models.CharField("Manzil", max_length=250, blank=True)
    lat = models.DecimalField("Kenglik", max_digits=9, decimal_places=6, null=True, blank=True)
    lon = models.DecimalField("Uzunlik", max_digits=9, decimal_places=6, null=True, blank=True)
    is_active = models.BooleanField("Faol", default=True)

    class Meta:
        verbose_name = "Ombor"
        verbose_name_plural = "Omborlar"
        ordering = ["id"]

    def __str__(self):
        return self.name

    @classmethod
    def default(cls):
        return cls.objects.filter(is_active=True).first()


class StockItem(models.Model):
    product = models.ForeignKey("catalog.Product", on_delete=models.CASCADE, related_name="stock", verbose_name="Mahsulot")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="stock", verbose_name="Ombor")
    quantity = models.PositiveIntegerField("Omborda (jismonan)", default=0)
    reserved = models.PositiveIntegerField("Zahiralangan", default=0)

    class Meta:
        verbose_name = "Ombor qoldig'i"
        verbose_name_plural = "Ombor qoldiqlari"
        constraints = [
            models.UniqueConstraint(fields=["product", "warehouse"], name="uniq_product_warehouse"),
            models.CheckConstraint(condition=Q(reserved__lte=F("quantity")), name="reserved_not_above_quantity"),
        ]

    def __str__(self):
        return f"{self.product} @ {self.warehouse}: {self.available}"

    @property
    def available(self):
        return self.quantity - self.reserved


class StockMovement(models.Model):
    """Kirim-chiqim jurnali (audit uchun)."""
    class Kind(models.TextChoices):
        RECEIPT = "receipt", "Kirim"
        RESERVE = "reserve", "Zahiralash"
        RELEASE = "release", "Zahirani bo'shatish"
        SHIPMENT = "shipment", "Chiqim (yetkazildi)"
        RETURN = "return", "Qaytarish"
        ADJUST = "adjust", "Tuzatish"

    product = models.ForeignKey("catalog.Product", on_delete=models.CASCADE, related_name="movements")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT)
    kind = models.CharField(max_length=20, choices=Kind.choices)
    quantity = models.IntegerField()
    order_id = models.BigIntegerField(null=True, blank=True)
    actor = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Ombor harakati"
        verbose_name_plural = "Ombor harakatlari"
        ordering = ["-created_at"]
