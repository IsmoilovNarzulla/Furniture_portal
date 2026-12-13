from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import Address
from apps.cart.cart import Cart
from apps.core.permissions import role_required
from apps.delivery.models import Delivery
from apps.delivery.services import quote_for
from apps.inventory.models import StockItem
from apps.payments.services import start_payment

from .forms import AssignCourierForm, CheckoutForm
from .models import Order
from .services import EmptyCart, OutOfStock, SlotFull, create_order
from .state import InvalidTransition, change_status


# ------------------------------------------------------------------ mijoz
@login_required
def checkout(request):
    cart = Cart(request)
    lines = [(p, q) for p, q, _ in cart.lines()]
    if not lines:
        messages.info(request, "Savatingiz bo'sh.")
        return redirect("catalog:list")
    if not request.user.addresses.exists():
        messages.info(request, "Avval yetkazib berish manzilini kiriting.")
        return redirect(f"{reverse('accounts:address_add')}?next={reverse('orders:checkout')}")

    form = CheckoutForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        cd = form.cleaned_data
        try:
            order = create_order(request.user, lines, cd["address"], cd["slot"], cd["with_assembly"], cd["payment_method"], cd["comment"])
        except OutOfStock as exc:
            messages.error(request, f"{exc} Savatdagi miqdorni kamaytiring.")
            return redirect("cart:detail")
        except SlotFull:
            messages.error(request, "Tanlangan vaqt oralig'i band bo'lib qoldi, boshqasini tanlang.")
        except EmptyCart:
            return redirect("catalog:list")
        else:
            cart.clear()
            if order.payment_method == Order.Payment.CARD:
                payment = start_payment(order)
                return redirect("payments:pay", pk=payment.pk)
            messages.success(request, f"Buyurtma №{order.number} qabul qilindi.")
            return redirect("orders:detail", pk=order.pk)

    goods_total = sum((p.price * q for p, q in lines), Decimal("0"))
    return render(request, "orders/checkout.html", {"form": form, "rows": [(p, q, p.price * q) for p, q in lines], "goods_total": goods_total})


@login_required
def order_list(request):
    qs = request.user.orders.select_related("delivery__slot")
    page = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(request, "orders/list.html", {"page": page})


def _own_or_staff(request, pk):
    order = get_object_or_404(Order.objects.select_related("address", "user", "delivery__slot", "delivery__courier").prefetch_related("items__product", "logs"), pk=pk)
    if order.user_id != request.user.id and request.user.role not in ("manager", "warehouse", "courier", "admin"):
        raise PermissionDenied
    return order


@login_required
def order_detail(request, pk):
    order = _own_or_staff(request, pk)
    return render(request, "orders/detail.html", {"order": order, "can_cancel": order.status in ("new", "paid", "confirmed") and (order.user_id == request.user.id or request.user.is_manager),
                                                  "can_return": order.status == "delivered" and order.user_id == request.user.id})


@login_required
@require_POST
def order_cancel(request, pk):
    order = _own_or_staff(request, pk)
    if order.user_id != request.user.id and not request.user.is_manager:
        raise PermissionDenied
    try:
        change_status(order, "cancelled", request.user, "Bekor qilindi")
        messages.success(request, "Buyurtma bekor qilindi.")
    except InvalidTransition as exc:
        messages.error(request, str(exc))
    return redirect("orders:detail", pk=pk)


@login_required
@require_POST
def order_return(request, pk):
    from django.conf import settings
    order = _own_or_staff(request, pk)
    if order.user_id != request.user.id:
        raise PermissionDenied
    delivered_at = getattr(order.delivery, "delivered_at", None)
    if not delivered_at or timezone.now() - delivered_at > timedelta(days=settings.RETURN_WINDOW_DAYS):
        messages.error(request, f"Qaytarish muddati ({settings.RETURN_WINDOW_DAYS} kun) o'tgan.")
    else:
        change_status(order, "returned", request.user, "Mijoz qaytarish so'radi")
        messages.success(request, "Buyurtma qaytarish uchun qayd etildi.")
    return redirect("orders:detail", pk=pk)


# ------------------------------------------------------------------ menejer
@role_required("manager")
def manage_list(request):
    qs = Order.objects.select_related("user", "delivery__slot", "delivery__courier")
    status = request.GET.get("status")
    if status:
        qs = qs.filter(status=status)
    q = request.GET.get("q", "").strip()
    if q:
        cond = Q(user__email__icontains=q) | Q(user__full_name__icontains=q)
        if q.isdigit():
            cond |= Q(pk=int(q))
        qs = qs.filter(cond)
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(request, "manage/orders.html", {"page": page, "statuses": Order.Status.choices, "current": status or "", "q": q})


@role_required("manager")
def manage_detail(request, pk):
    order = _own_or_staff(request, pk)
    return render(request, "manage/order_detail.html", {"order": order, "courier_form": AssignCourierForm(initial={"courier": order.delivery.courier_id})})


@role_required("manager")
@require_POST
def manage_action(request, pk, action):
    order = get_object_or_404(Order, pk=pk)
    try:
        if action == "confirm":
            change_status(order, "confirmed", request.user, "Menejer tasdiqladi")
        elif action == "cancel":
            change_status(order, "cancelled", request.user, "Menejer bekor qildi")
        elif action == "mark-paid":   # bank o'tkazmasi tushganda
            change_status(order, "paid", request.user, "To'lov qo'lda tasdiqlandi")
        elif action == "assign":
            form = AssignCourierForm(request.POST)
            if form.is_valid():
                Delivery.objects.filter(order=order).update(courier=form.cleaned_data["courier"])
            else:
                messages.error(request, "Kuryer tanlanmadi.")
                return redirect("orders:manage_detail", pk=pk)
        else:
            raise PermissionDenied
        messages.success(request, "Bajarildi.")
    except InvalidTransition as exc:
        messages.error(request, str(exc))
    return redirect("orders:manage_detail", pk=pk)


@role_required("manager")
def reports(request):
    today = timezone.localdate()
    since = today - timedelta(days=int(request.GET.get("days", 30) or 30))
    paid_like = Order.objects.exclude(status__in=["cancelled", "new"]).filter(created_at__date__gte=since)
    by_day = paid_like.annotate(d=TruncDate("created_at")).values("d").annotate(n=Count("id"), total=Sum("total_amount")).order_by("d")
    by_status = Order.objects.filter(created_at__date__gte=since).values("status").annotate(n=Count("id"), total=Sum("total_amount"))
    status_names = dict(Order.Status.choices)
    by_status = [{"name": status_names.get(r["status"], r["status"]), **r} for r in by_status]
    totals = paid_like.aggregate(n=Count("id"), total=Sum("total_amount"), fees=Sum("delivery_fee"))
    top = (paid_like.values("items__product__name").annotate(qty=Sum("items__quantity")).order_by("-qty")[:10])
    return render(request, "manage/reports.html", {"by_day": by_day, "by_status": by_status, "totals": totals, "top": top, "since": since})


# ------------------------------------------------------------------ omborchi
@role_required("warehouse")
def warehouse_panel(request):
    orders = Order.objects.filter(status__in=["confirmed", "packing"]).select_related("user", "delivery__slot", "delivery__courier").prefetch_related("items__product").order_by("delivery__slot__date", "delivery__slot__start_time")
    stock = StockItem.objects.select_related("product", "warehouse").order_by("product__name")
    low = [s for s in stock if s.available <= 3]
    return render(request, "manage/warehouse.html", {"orders": orders, "stock": stock, "low": low})


@role_required("warehouse")
@require_POST
def warehouse_action(request, pk, action):
    order = get_object_or_404(Order, pk=pk)
    target = {"start-packing": "packing", "handover": "shipping"}.get(action)
    if not target:
        raise PermissionDenied
    try:
        change_status(order, target, request.user, "Omborchi")
        messages.success(request, "Bajarildi.")
    except InvalidTransition as exc:
        messages.error(request, str(exc))
    return redirect("orders:warehouse")


# ------------------------------------------------------------------ kuryer
@role_required("courier")
def courier_panel(request):
    qs = Delivery.objects.filter(order__status__in=["packing", "shipping"]).select_related("order__address", "order__user", "slot").order_by("slot__date", "slot__start_time")
    if request.user.role == "courier":
        qs = qs.filter(courier=request.user)
    return render(request, "manage/courier.html", {"deliveries": qs})


@role_required("courier")
@require_POST
def courier_deliver(request, pk):
    delivery = get_object_or_404(Delivery, pk=pk)
    if request.user.role == "courier" and delivery.courier_id != request.user.id:
        raise PermissionDenied
    try:
        change_status(delivery.order, "delivered", request.user, "Kuryer yetkazdi")
        messages.success(request, "Buyurtma yetkazildi deb belgilandi.")
    except InvalidTransition as exc:
        messages.error(request, str(exc))
    return redirect("orders:courier")
