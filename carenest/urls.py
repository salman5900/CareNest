"""Root URL configuration for CareNest."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("accounts/", include("accounts.urls")),
    path("assistance/", include("assistance.urls")),
    path("health/", include("health.urls")),
    path("safety/", include("safety.urls")),
]
