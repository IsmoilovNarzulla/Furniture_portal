from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render

from apps.orders.models import Order


def _order_for(request, pk):
    order = get_object_or_404(Order.objects.select_related("user", "address", "delivery__slot").prefetch_related("items__product"), pk=pk)
    if order.user_id != request.user.id and request.user.role not in ("manager", "admin"):
        raise PermissionDenied
    return order


@login_required
def invoice(request, pk):
    order = _order_for(request, pk)
    return render(request, "documents/invoice.html", {"order": order, "seller": settings.SELLER, "company": getattr(order.user, "company", None)})


@login_required
def act(request, pk):
    order = _order_for(request, pk)
    return render(request, "documents/act.html", {"order": order, "seller": settings.SELLER, "company": getattr(order.user, "company", None)})
