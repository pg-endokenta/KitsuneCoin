from __future__ import annotations

from django.urls import include, path
from django.conf.urls.i18n import i18n_patterns

urlpatterns = [
    path("i18n/", include("django.conf.urls.i18n")),
]

urlpatterns += [
    path("api/", include("app.api.urls")),
]

urlpatterns += i18n_patterns(
    path("", include("app.web.urls")),
)
