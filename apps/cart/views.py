from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.catalog.models import Product

from .cart import Cart


def _int(value, default=1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def detail(request):
    cart = Cart(request)
    lines = cart.lines()
    # sessiyada qolgan, lekin endi mavjud bo'lmagan mahsulotlarni tozalaymiz
    valid = {str(p.id) for p, _, _ in lines}
    for key in list(cart.items):
        if key not in valid:
            cart.items.pop(key)
            request.session.modified = True
    rows = [{"product": p, "qty": q, "total": t, "avail": p.available_qty()} for p, q, t in lines]
    return render(request, "cart/detail.html", {"rows": rows, "total": cart.total(), "weight": cart.total_weight()})


@require_POST
def add(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    qty = max(1, _int(request.POST.get("qty"), 1))
    Cart(request).add(product.id, qty)
    messages.success(request, f"«{product.name}» savatga qo'shildi.")
    return redirect(request.POST.get("next") or "cart:detail")


@require_POST
def update(request, product_id):
    Cart(request).set_quantity(product_id, _int(request.POST.get("qty"), 1))
    return redirect("cart:detail")


@require_POST
def remove(request, product_id):
    Cart(request).remove(product_id)
    return redirect("cart:detail")
