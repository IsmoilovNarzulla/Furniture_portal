from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "provider", "external_id", "amount", "status", "created_at")
    list_filter = ("provider", "status")
    readonly_fields = [f.name for f in Payment._meta.fields]
