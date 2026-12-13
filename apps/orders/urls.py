from django.urls import path

from . import views

app_name = "orders"
urlpatterns = [
    path("buyurtma/rasmiylashtirish/", views.checkout, name="checkout"),
    path("buyurtmalar/", views.order_list, name="list"),
    path("buyurtmalar/<int:pk>/", views.order_detail, name="detail"),
    path("buyurtmalar/<int:pk>/bekor/", views.order_cancel, name="cancel"),
    path("buyurtmalar/<int:pk>/qaytarish/", views.order_return, name="return"),
    # xodimlar uchun
    path("menejer/", views.manage_list, name="manage_list"),
    path("menejer/hisobotlar/", views.reports, name="reports"),
    path("menejer/buyurtma/<int:pk>/", views.manage_detail, name="manage_detail"),
    path("menejer/buyurtma/<int:pk>/<slug:action>/", views.manage_action, name="manage_action"),
    path("ombor/", views.warehouse_panel, name="warehouse"),
    path("ombor/buyurtma/<int:pk>/<slug:action>/", views.warehouse_action, name="warehouse_action"),
    path("kuryer/", views.courier_panel, name="courier"),
    path("kuryer/<int:pk>/yetkazildi/", views.courier_deliver, name="courier_deliver"),
]
