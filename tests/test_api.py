from __future__ import annotations

import uuid as uuidlib
import pytest
from django.urls import reverse
from django.test import Client

from app.accounts.models import Account, AccountMember, User
from app.coins.models import Coin
from app.ledger.models import WalletBalance, Transaction


@pytest.mark.django_db(transaction=True)
def test_register_and_login_and_user_account_flow():
    client = Client()

    # Register
    res = client.post("/api/auth/register", data={"password": "secret123"})
    assert res.status_code == 201
    user_uuid = res.json()["uuid"]
    assert User.objects.filter(id=user_uuid).exists()

    # USER account exists and membership is owner
    user = User.objects.get(id=user_uuid)
    am = AccountMember.objects.filter(user=user, account__kind="USER", role="owner").first()
    assert am is not None

    # Login
    res = client.post("/api/auth/login", data={"uuid": user_uuid, "password": "secret123"})
    assert res.status_code == 200 and res.json()["ok"] is True

    # Accounts listing includes USER account
    res = client.get("/api/accounts")
    assert res.status_code == 200
    account_ids = {a["id"] for a in res.json()["accounts"]}
    assert str(am.account_id) in account_ids


@pytest.mark.django_db(transaction=True)
def test_coin_creation_mint_and_wallet():
    client = Client()
    res = client.post("/api/auth/register", data={"password": "p4ssw0rd"})
    user_uuid = res.json()["uuid"]
    client.post("/api/auth/login", data={"uuid": user_uuid, "password": "p4ssw0rd"})

    res = client.post(
        "/api/coins",
        data={"name": "Fox Coin", "ticker": "FOX"},
    )
    assert res.status_code == 201
    coin_payload = res.json()["coin"]
    coin_id = coin_payload["id"]
    issuer_account_id = res.json()["issuer_account"]["id"]
    assert coin_payload["supply_cap"] == 1_000_000

    # Check objects
    coin = Coin.objects.get(id=coin_id)
    assert str(coin.issuer_account_id) == issuer_account_id
    # Membership owner
    assert AccountMember.objects.filter(
        account_id=issuer_account_id, user_id=user_uuid, role="owner"
    ).exists()
    # Issuer balance row exists
    assert WalletBalance.objects.filter(account_id=issuer_account_id, coin_id=coin_id).exists()

    # Mint
    res = client.post(f"/api/coins/{coin_id}/mint", data={"amount": 500, "memo": "airdrop"})
    assert res.status_code == 201
    # Issuer balance should be 500
    wb = WalletBalance.objects.get(account_id=issuer_account_id, coin_id=coin_id)
    assert wb.balance == 500
    # Transaction recorded
    tx = Transaction.objects.get(id=res.json()["tx_id"])
    assert tx.kind == "MINT" and tx.to_account_id == uuidlib.UUID(issuer_account_id)
    assert tx.memo == "airdrop"
