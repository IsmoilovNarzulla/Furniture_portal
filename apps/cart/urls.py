from django.urls import path

from . import views

app_name = "cart"
urlpatterns = [
    path("", views.detail, name="detail"),
    path("qoshish/<int:product_id>/", views.add, name="add"),
    path("yangilash/<int:product_id>/", views.update, name="update"),
    path("olib-tashlash/<int:product_id>/", views.remove, name="remove"),
]
