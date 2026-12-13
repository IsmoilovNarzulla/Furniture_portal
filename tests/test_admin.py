import pytest
from django.contrib import admin
from django.urls import reverse

from tests.conftest import PASSWORD, make_user

pytestmark = pytest.mark.django_db


def test_all_admin_pages_render(client, order):
    su = make_user("root@test.uz", "admin", is_staff=True, is_superuser=True)
    client.login(username=su.email, password=PASSWORD)
    for model, _ in admin.site._registry.items():
        info = (model._meta.app_label, model._meta.model_name)
        r = client.get(reverse("admin:%s_%s_changelist" % info))
        assert r.status_code == 200, info
        r = client.get(reverse("admin:%s_%s_add" % info))
        assert r.status_code in (200, 403), info      # 403: qo'shish taqiqlangan modellar (masalan, Tariff mavjud bo'lsa)
    assert client.get(reverse("admin:orders_order_change", args=[order.pk])).status_code == 200
    assert client.get(reverse("admin:accounts_user_add")).status_code == 200
