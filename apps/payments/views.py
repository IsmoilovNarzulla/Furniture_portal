import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Payment
from .services import build_signed, process_notification, start_payment, verify_signature


@csrf_exempt            # tashqi tizim so'rovi; himoya imzo tekshiruvi orqali amalga oshadi
@require_POST
def webhook(request):
    if not verify_signature(request.body, request.headers.get("X-Signature", "")):
        return HttpResponse(status=403)
    try:
        data = json.loads(request.body)
    except ValueError:
        return HttpResponse(status=400)
    result = process_notification(data)
    return JsonResponse({"ok": result in ("ok", "duplicate"), "result": result}, status=200 if result != "not_found" else 404)


@login_required
def pay(request, pk):
    """Sinov (demo) to'lov shlyuzi sahifasi — real shlyuz ulanmaguncha."""
    payment = get_object_or_404(Payment.objects.select_related("order"), pk=pk, order__user=request.user)
    if not settings.ENABLE_DEMO_GATEWAY:
        raise Http404
    return render(request, "payments/pay.html", {"payment": payment})


@login_required
@require_POST
def demo_result(request, pk):
    if not settings.ENABLE_DEMO_GATEWAY:
        raise Http404
    payment = get_object_or_404(Payment, pk=pk, order__user=request.user)
    ok = request.POST.get("result") == "success"
    # real shlyuz kabi: server o'z webhook mantig'ini imzolangan so'rov bilan chaqiradi
    raw, _sig = build_signed({"provider": payment.provider, "transaction_id": payment.external_id,
                              "status": "success" if ok else "failed", "amount": str(payment.amount)})
    process_notification(json.loads(raw))
    messages.success(request, "To'lov qabul qilindi." if ok else "To'lov bekor qilindi.")
    return redirect("orders:detail", pk=payment.order_id)


@login_required
@require_POST
def retry(request, order_id):
    from apps.orders.models import Order
    order = get_object_or_404(Order, pk=order_id, user=request.user, status="new", payment_method="card")
    payment = order.payments.filter(status="pending").first() or start_payment(order)
    return redirect("payments:pay", pk=payment.pk)
