from django.conf import settings
from django.db import models
from django.db.models import Q

from .pricing import DEFAULT_TARIFF


class Tariff(models.Model):
    """Yetkazib berish tariflari (bitta yozuv). Menejer kodni o'zgartirmay yangilaydi."""
    base = models.DecimalField("Bazaviy tarif B (so'm)", max_digits=10, decimal_places=0, default=DEFAULT_TARIFF["base"])
    per_km = models.DecimalField("Har bir km uchun k1 (so'm)", max_digits=10, decimal_places=0, default=DEFAULT_TARIFF["per_km"])
    free_weight_kg = models.DecimalField("Bepul vazn chegarasi W0 (kg)", max_digits=8, decimal_places=2, default=DEFAULT_TARIFF["free_weight_kg"])
    per_extra_kg = models.DecimalField("Ortiqcha kg uchun k2 (so'm)", max_digits=10, decimal_places=0, default=DEFAULT_TARIFF["per_extra_kg"])
    per_floor_no_lift = models.DecimalField("Liftsiz qavat uchun k3 (so'm)", max_digits=10, decimal_places=0, default=DEFAULT_TARIFF["per_floor_no_lift"])
    assembly_per_item = models.DecimalField("Yig'ish (1 dona) k4 (so'm)", max_digits=10, decimal_places=0, default=DEFAULT_TARIFF["assembly_per_item"])

    class Meta:
        verbose_name = "Yetkazib berish tarifi"
        verbose_name_plural = "Yetkazib berish tariflari"

    def __str__(self):
        return "Yetkazib berish tarifi"

    def as_dict(self):
        return {k: getattr(self, k) for k in DEFAULT_TARIFF}

    @classmethod
    def current(cls):
        obj = cls.objects.order_by("id").first()
        return obj.as_dict() if obj else dict(DEFAULT_TARIFF)


class DeliverySlot(models.Model):
    date = models.DateField("Sana")
    start_time = models.TimeField("Boshlanishi")
    end_time = models.TimeField("Tugashi")
    capacity = models.PositiveSmallIntegerField("Sig'imi (buyurtmalar)", default=5)

    class Meta:
        verbose_name = "Yetkazib berish vaqt oralig'i"
        verbose_name_plural = "Yetkazib berish vaqt oraliqlari"
        ordering = ["date", "start_time"]
        constraints = [
            models.UniqueConstraint(fields=["date", "start_time"], name="uniq_slot_date_start"),
            models.CheckConstraint(condition=Q(end_time__gt=models.F("start_time")), name="slot_end_after_start"),
        ]

    def __str__(self):
        return f"{self.date:%d.%m.%Y} {self.start_time:%H:%M}–{self.end_time:%H:%M}"

    def booked_count(self):
        return self.deliveries.exclude(status=Delivery.Status.CANCELLED).count()

    @property
    def free(self):
        return max(0, self.capacity - self.booked_count())


class Delivery(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planned", "Rejalashtirilgan"
        OUT = "out", "Yo'lda"
        DELIVERED = "delivered", "Yetkazildi"
        FAILED = "failed", "Yetkazib bo'lmadi"
        CANCELLED = "cancelled", "Bekor qilindi"

    order = models.OneToOneField("orders.Order", on_delete=models.CASCADE, related_name="delivery")
    slot = models.ForeignKey(DeliverySlot, null=True, on_delete=models.SET_NULL, related_name="deliveries")
    courier = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="deliveries", limit_choices_to={"role": "courier"})
    with_assembly = models.BooleanField("Yig'ish xizmati", default=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNED)
    delivered_at = models.DateTimeField(null=True, blank=True)
    notes = models.CharField(max_length=250, blank=True)

    class Meta:
        verbose_name = "Yetkazib berish"
        verbose_name_plural = "Yetkazib berishlar"

    def __str__(self):
        return f"Yetkazib berish #{self.order_id} ({self.get_status_display()})"
