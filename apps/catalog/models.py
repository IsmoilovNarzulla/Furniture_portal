from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils.text import slugify


class Category(models.Model):
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children", verbose_name="Ota toifa")
    name = models.CharField("Nomi", max_length=120)
    slug = models.SlugField("Slug", unique=True)

    class Meta:
        verbose_name = "Toifa"
        verbose_name_plural = "Toifalar"
        ordering = ["name"]

    def __str__(self):
        return self.name if not self.parent else f"{self.parent} → {self.name}"

    def descendant_ids(self):
        ids, stack = [], [self]
        while stack:
            node = stack.pop()
            ids.append(node.id)
            stack.extend(node.children.all())
        return ids


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products", verbose_name="Toifa")
    sku = models.CharField("Artikul (SKU)", max_length=40, unique=True)
    name = models.CharField("Nomi", max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField("Tavsif", blank=True)
    price = models.DecimalField("Narxi (so'm)", max_digits=12, decimal_places=2)
    width_cm = models.PositiveSmallIntegerField("Eni (sm)")
    depth_cm = models.PositiveSmallIntegerField("Chuqurligi (sm)")
    height_cm = models.PositiveSmallIntegerField("Balandligi (sm)")
    weight_kg = models.DecimalField("Vazni (kg)", max_digits=7, decimal_places=2)
    material = models.CharField("Material", max_length=60, blank=True)
    color = models.CharField("Rang", max_length=40, blank=True)
    assembly_required = models.BooleanField("Yig'ish talab etiladi", default=False)
    is_active = models.BooleanField("Faol", default=True)
    image = models.ImageField("Rasm", upload_to="products/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Mahsulot"
        verbose_name_plural = "Mahsulotlar"
        ordering = ["name"]
        indexes = [models.Index(fields=["category", "is_active"])]
        constraints = [
            models.CheckConstraint(condition=Q(price__gt=0), name="product_price_positive"),
            models.CheckConstraint(condition=Q(weight_kg__gt=0), name="product_weight_positive"),
        ]

    def __str__(self):
        return f"{self.name} ({self.sku})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"{self.name}-{self.sku}") or self.sku.lower()
            self.slug = base[:220]
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:detail", args=[self.slug])

    @property
    def size_display(self):
        return f"{self.width_cm}×{self.depth_cm}×{self.height_cm} sm"

    def available_qty(self):
        total = 0
        for s in self.stock.all():
            total += s.quantity - s.reserved
        return total
