from django.contrib import admin

from .models import Order, OrderItem, OrderStatusLog


class ItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "warehouse", "quantity", "unit_price")
    can_delete = False


class LogInline(admin.TabularInline):
    model = OrderStatusLog
    extra = 0
    readonly_fields = ("old", "new", "actor", "note", "created_at")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "payment_method", "total_amount", "created_at")
    list_filter = ("status", "payment_method")
    search_fields = ("id", "user__email", "user__full_name")
    readonly_fields = ("status", "goods_amount", "delivery_fee", "total_amount", "created_at", "updated_at")
    inlines = [ItemInline, LogInline]
