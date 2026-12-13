from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Ofis mebellari portali — boshqaruv"
admin.site.site_title = "Ofis mebellari portali"
admin.site.index_title = "Boshqaruv paneli"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.api.urls")),
    path("savat/", include("apps.cart.urls")),
    path("profil/", include("apps.accounts.urls")),
    path("", include("apps.payments.urls")),
    path("", include("apps.documents.urls")),
    path("", include("apps.orders.urls")),
    path("", include("apps.catalog.urls")),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
