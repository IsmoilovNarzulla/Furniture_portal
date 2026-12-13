from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.payments.views import webhook

from . import views

router = DefaultRouter()
router.register("orders", views.OrderViewSet, basename="order")

app_name = "api"
urlpatterns = [
    path("auth/token/", views.TokenView.as_view(), name="token"),
    path("categories/", views.CategoryList.as_view(), name="categories"),
    path("products/", views.ProductList.as_view(), name="products"),
    path("products/<int:pk>/", views.ProductDetail.as_view(), name="product"),
    path("delivery/quote/", views.QuoteView.as_view(), name="quote"),
    path("delivery/slots/", views.SlotList.as_view(), name="slots"),
    path("payments/webhook/", webhook, name="payment_webhook"),
    path("courier/tasks/", views.CourierTasks.as_view(), name="courier_tasks"),
    path("deliveries/<int:pk>/status/", views.DeliveryStatus.as_view(), name="delivery_status"),
    path("reports/sales/", views.SalesReport.as_view(), name="sales_report"),
    path("", include(router.urls)),
]
