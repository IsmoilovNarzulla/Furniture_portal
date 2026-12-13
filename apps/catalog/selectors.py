from decimal import Decimal, InvalidOperation

from django.db.models import F, Q, Sum

from .models import Category, Product


def _dec(value):
    try:
        return Decimal(value)
    except (InvalidOperation, TypeError):
        return None


def filter_products(params):
    """GET parametrlari bo'yicha mahsulotlarni filtrlaydi (veb va API uchun umumiy)."""
    qs = (Product.objects.filter(is_active=True)
          .select_related("category")
          .annotate(avail=Sum(F("stock__quantity") - F("stock__reserved"))))
    cat = params.get("category")
    if cat:
        category = Category.objects.filter(slug=cat).first()
        qs = qs.filter(category_id__in=category.descendant_ids()) if category else qs.none()
    q = (params.get("q") or "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(sku__icontains=q) | Q(description__icontains=q))
    lo, hi = _dec(params.get("min_price")), _dec(params.get("max_price"))
    if lo is not None:
        qs = qs.filter(price__gte=lo)
    if hi is not None:
        qs = qs.filter(price__lte=hi)
    if params.get("material"):
        qs = qs.filter(material__iexact=params["material"])
    if params.get("color"):
        qs = qs.filter(color__iexact=params["color"])
    if params.get("in_stock") in ("1", "true", "on", True):
        qs = qs.filter(avail__gt=0)
    order = {"price": "price", "-price": "-price", "name": "name", "new": "-created_at"}.get(params.get("sort"), "name")
    return qs.order_by(order)
