from django.urls import path

from . import views

app_name = "documents"
urlpatterns = [
    path("hisob-faktura/<int:pk>/", views.invoice, name="invoice"),
    path("dalolatnoma/<int:pk>/", views.act, name="act"),
]
