from rest_framework import serializers

from apps.catalog.models import Category, Product
from apps.delivery.models import Delivery, DeliverySlot
from apps.orders.models import Order, OrderItem


class CategorySerializer(serializers.ModelSerializer):
    parent = serializers.SlugRelatedField(slug_field="slug", read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "parent"]


class ProductSerializer(serializers.ModelSerializer):
    category = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    available = serializers.SerializerMethodField()
    image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["id", "sku", "name", "slug", "category", "description", "price", "width_cm", "depth_cm", "height_cm",
                  "weight_kg", "material", "color", "assembly_required", "available", "image"]

    def get_available(self, obj):
        avail = getattr(obj, "avail", None)
        return max(0, avail if avail is not None else obj.available_qty())

    def get_image(self, obj):
        if not obj.image:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.image.url) if request else obj.image.url


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = OrderItem
        fields = ["product", "product_name", "quantity", "unit_price"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    slot = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ["id", "status", "status_display", "total_amount", "goods_amount", "delivery_fee", "payment_method",
                  "comment", "created_at", "slot", "items"]
        read_only_fields = fields

    def get_slot(self, obj):
        d = getattr(obj, "delivery", None)
        return str(d.slot) if d and d.slot else None


class LineSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    qty = serializers.IntegerField(min_value=1, max_value=999)


class QuoteSerializer(serializers.Serializer):
    address_id = serializers.IntegerField()
    with_assembly = serializers.BooleanField(default=False)
    items = LineSerializer(many=True, required=False)


class OrderCreateSerializer(serializers.Serializer):
    address_id = serializers.IntegerField()
    slot_id = serializers.IntegerField()
    with_assembly = serializers.BooleanField(default=False)
    payment_method = serializers.ChoiceField(choices=Order.Payment.choices)
    comment = serializers.CharField(required=False, allow_blank=True, max_length=300, default="")
    items = LineSerializer(many=True, allow_empty=False)


class SlotSerializer(serializers.ModelSerializer):
    free = serializers.IntegerField(read_only=True)

    class Meta:
        model = DeliverySlot
        fields = ["id", "date", "start_time", "end_time", "capacity", "free"]


class CourierTaskSerializer(serializers.ModelSerializer):
    order = OrderSerializer(read_only=True)
    address = serializers.SerializerMethodField()
    slot = serializers.StringRelatedField()

    class Meta:
        model = Delivery
        fields = ["id", "status", "slot", "with_assembly", "address", "order"]

    def get_address(self, obj):
        a = obj.order.address
        return f"{a.city}, {a.street}, {a.floor}-qavat" + ("" if a.has_lift else " (lift yo'q)")
