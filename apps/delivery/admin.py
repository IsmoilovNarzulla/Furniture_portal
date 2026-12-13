from django.contrib import admin

from .models import Delivery, DeliverySlot, Tariff


@admin.register(Tariff)
class TariffAdmin(admin.ModelAdmin):
    list_display = ("__str__", "base", "per_km", "free_weight_kg", "per_extra_kg", "per_floor_no_lift", "assembly_per_item")

    def has_add_permission(self, request):
        return not Tariff.objects.exists()


@admin.register(DeliverySlot)
class DeliverySlotAdmin(admin.ModelAdmin):
    list_display = ("date", "start_time", "end_time", "capacity")
    list_filter = ("date",)


@admin.register(Delivery)
class DeliveryAdmin(admin.ModelAdmin):
    list_display = ("order", "slot", "courier", "with_assembly", "status", "delivered_at")
    list_filter = ("status", "courier")
