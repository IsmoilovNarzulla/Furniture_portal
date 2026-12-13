from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "accounts"
urlpatterns = [
    path("kirish/", views.RateLimitedLoginView.as_view(), name="login"),
    path("chiqish/", LogoutView.as_view(), name="logout"),
    path("royxatdan-otish/", views.register, name="register"),
    path("" , views.profile, name="profile"),
    path("manzil/yangi/", views.address_edit, name="address_add"),
    path("manzil/<int:pk>/", views.address_edit, name="address_edit"),
    path("manzil/<int:pk>/ochirish/", views.address_delete, name="address_delete"),
]
