from __future__ import annotations

from django.urls import path
from rest_framework.schemas import get_schema_view
from . import views

app_name = "api"

urlpatterns = [
    path("auth/register", views.RegisterView.as_view(), name="register"),
    path("auth/login", views.LoginView.as_view(), name="login"),
    path("profile", views.ProfileView.as_view(), name="profile"),
    path("accounts", views.AccountListView.as_view(), name="accounts"),
    path("coins", views.CoinCreateView.as_view(), name="coins_create"),
    path("coins/<uuid:coin_id>/mint", views.MintView.as_view(), name="mint"),
    path("transfer", views.TransferView.as_view(), name="transfer"),
    path("wallet", views.WalletView.as_view(), name="wallet"),
    path("transactions", views.TransactionsView.as_view(), name="transactions"),
    # OpenAPI schema and docs
]
