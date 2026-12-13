from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from .models import Category, Product
from .selectors import filter_products


def home(request):
    featured = filter_products({"sort": "new"})[:8]
    categories = Category.objects.filter(parent__isnull=True)
    return render(request, "catalog/home.html", {"featured": featured, "categories": categories})


def product_list(request):
    qs = filter_products(request.GET)
    page = Paginator(qs, 12).get_page(request.GET.get("page"))
    materials = Product.objects.filter(is_active=True).exclude(material="").values_list("material", flat=True).distinct().order_by("material")
    colors = Product.objects.filter(is_active=True).exclude(color="").values_list("color", flat=True).distinct().order_by("color")
    return render(request, "catalog/list.html", {
        "page": page, "categories": Category.objects.filter(parent__isnull=True).prefetch_related("children"),
        "materials": materials, "colors": colors, "params": request.GET,
    })


def product_detail(request, slug):
    product = get_object_or_404(Product.objects.select_related("category"), slug=slug, is_active=True)
    related = Product.objects.filter(category=product.category, is_active=True).exclude(pk=product.pk)[:4]
    return render(request, "catalog/detail.html", {"product": product, "avail": product.available_qty(), "related": related})
