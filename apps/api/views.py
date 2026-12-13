from datetime import date as date_cls

from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from rest_framework import generics, mixins, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Address
from apps.cart.cart import Cart
from apps.catalog.models import Category, Product
from apps.catalog.selectors import filter_products
from apps.delivery.models import Delivery, DeliverySlot
from apps.delivery.services import quote_for
from apps.orders.models import Order
from apps.orders.services import OutOfStock, SlotFull, create_order
from apps.orders.state import InvalidTransition, change_status

from . import serializers as sz
from .permissions import IsCourier, IsManager


class TokenView(ObtainAuthToken):
    """POST {"username": <e-mail>, "password": ...} -> {"token": ...}"""
    throttle_scope = "auth"
    permission_classes = [AllowAny]


class CategoryList(generics.ListAPIView):
    queryset = Category.objects.select_related("parent")
    serializer_class = sz.CategorySerializer
    pagination_class = None
    permission_classes = [AllowAny]


class ProductList(generics.ListAPIView):
    serializer_class = sz.ProductSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return filter_products(self.request.query_params)


class ProductDetail(generics.RetrieveAPIView):
    serializer_class = sz.ProductSerializer
    permission_classes = [AllowAny]
    queryset = Product.objects.filter(is_active=True).select_related("category")


def _lines_from(items):
    products = {p.id: p for p in Product.objects.filter(id__in=[i["product_id"] for i in items], is_active=True)}
    missing = [i["product_id"] for i in items if i["product_id"] not in products]
    if missing:
        raise ValidationError({"items": f"Mahsulot topilmadi: {missing}"})
    merged = {}
    for i in items:
        merged[i["product_id"]] = merged.get(i["product_id"], 0) + i["qty"]
    return [(products[pid], qty) for pid, qty in merged.items()]


class QuoteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        s = sz.QuoteSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        address = get_object_or_404(Address, pk=d["address_id"], user=request.user)
        if d.get("items"):
            lines = _lines_from(d["items"])
        else:
            lines = [(p, q) for p, q, _ in Cart(request).lines()]
        if not lines:
            return Response({"detail": "Savat bo'sh."}, status=400)
        q = quote_for(lines, address, d["with_assembly"])
        return Response({k: str(v) if not isinstance(v, (bool, int)) else v for k, v in q.items()})


class SlotList(generics.ListAPIView):
    serializer_class = sz.SlotSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        qs = DeliverySlot.objects.filter(date__gte=date_cls.today())
        day = self.request.query_params.get("date")
        if day:
            qs = qs.filter(date=day)
        return qs[:60]

    def list(self, request, *args, **kwargs):
        data = [s for s in self.get_queryset() if s.free > 0]
        return Response(self.get_serializer(data, many=True).data)


class OrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = sz.OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Order.objects.select_related("delivery__slot").prefetch_related("items__product")
        u = self.request.user
        # obyekt darajasidagi nazorat: mijoz faqat o'z buyurtmalarini ko'radi
        return qs if u.role in ("manager", "admin", "warehouse") else qs.filter(user=u)

    def create(self, request):
        s = sz.OrderCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        address = get_object_or_404(Address, pk=d["address_id"], user=request.user)
        slot = get_object_or_404(DeliverySlot, pk=d["slot_id"])
        try:
            order = create_order(request.user, _lines_from(d["items"]), address, slot, d["with_assembly"], d["payment_method"], d["comment"])
        except (OutOfStock, SlotFull) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(sz.OrderSerializer(order).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[IsManager])
    def confirm(self, request, pk=None):
        return self._change(pk, "confirmed", request)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._change(pk, "cancelled", request)

    def _change(self, pk, target, request):
        order = self.get_object()
        try:
            order = change_status(order, target, request.user, "API")
        except InvalidTransition as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(sz.OrderSerializer(order).data)


class CourierTasks(generics.ListAPIView):
    serializer_class = sz.CourierTaskSerializer
    permission_classes = [IsCourier]
    pagination_class = None

    def get_queryset(self):
        qs = Delivery.objects.filter(order__status__in=["packing", "shipping"]).select_related("order__address", "slot")
        return qs if self.request.user.role == "admin" else qs.filter(courier=self.request.user)


class DeliveryStatus(APIView):
    permission_classes = [IsCourier]

    def patch(self, request, pk):
        delivery = get_object_or_404(Delivery, pk=pk)
        if request.user.role == "courier" and delivery.courier_id != request.user.id:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if request.data.get("status") != "delivered":
            return Response({"detail": "Faqat 'delivered' holatiga o'tkazish mumkin."}, status=400)
        try:
            change_status(delivery.order, "delivered", request.user, "API (kuryer)")
        except InvalidTransition as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response({"status": "delivered"})


class SalesReport(APIView):
    permission_classes = [IsManager]

    def get(self, request):
        qs = Order.objects.exclude(status__in=["cancelled", "new"])
        if request.query_params.get("from"):
            qs = qs.filter(created_at__date__gte=request.query_params["from"])
        if request.query_params.get("to"):
            qs = qs.filter(created_at__date__lte=request.query_params["to"])
        rows = qs.annotate(day=TruncDate("created_at")).values("day").annotate(orders=Count("id"), total=Sum("total_amount")).order_by("day")
        return Response({"rows": [{"day": r["day"], "orders": r["orders"], "total": str(r["total"])} for r in rows],
                         "totals": {"orders": qs.count(), "total": str(qs.aggregate(t=Sum("total_amount"))["t"] or 0)}})
