from django.contrib import admin

from apps.inventory.models import StockItem

from .models import Category, Product


class StockInline(admin.TabularInline):
    model = StockItem
    extra = 0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "category", "price", "weight_kg", "assembly_required", "is_active")
    list_filter = ("category", "is_active", "assembly_required", "material")
    search_fields = ("name", "sku")
    inlines = [StockInline]
