from django.urls import path

from . import views

app_name = "payments"
urlpatterns = [
    path("tolov/<int:pk>/", views.pay, name="pay"),
    path("tolov/<int:pk>/natija/", views.demo_result, name="demo_result"),
    path("tolov/qayta/<int:order_id>/", views.retry, name="retry"),
]
