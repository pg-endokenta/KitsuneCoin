from __future__ import annotations

from django.urls import path
from . import views

app_name = "web"

urlpatterns = [
    path("", views.home, name="home"),
    path("register", views.register, name="register"),
    path("login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),
    path("profile", views.profile, name="profile"),
    path("coin/create", views.coin_create, name="coin_create"),
    path("mint/<uuid:coin_id>", views.mint_view, name="mint"),
    path("transfer", views.transfer_view, name="transfer"),
]
