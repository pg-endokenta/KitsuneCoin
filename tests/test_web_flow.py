from __future__ import annotations

import pytest
from django.test import Client

from app.accounts.middleware import SESSION_KEY
from app.accounts.models import Account, AccountMember, User
from app.accounts.passwords import hash_password
from app.ledger.services import create_coin, mint


@pytest.mark.django_db
def test_redirect_to_issuer_after_coin_create():
    u = User.objects.create(password_hash=hash_password("x"))
    # user needs at least one USER account for navigation
    user_acc = Account.objects.create(kind="USER")
    AccountMember.objects.create(account=user_acc, user=u, role="owner")

    c = Client()
    s = c.session
    s[SESSION_KEY] = str(u.id)
    s.save()

    res = c.post("/en/coin/create", data={"name": "New Coin"})
    # 302 redirect to home with account_id=issuer
    assert res.status_code in (301, 302)
    loc = res["Location"]
    assert "/?account_id=" in loc


@pytest.mark.django_db
def test_redirect_to_issuer_after_mint():
    u = User.objects.create(password_hash=hash_password("x"))
    user_acc = Account.objects.create(kind="USER")
    AccountMember.objects.create(account=user_acc, user=u, role="owner")

    coin = create_coin(str(u.id), "DemoX", None)

    c = Client()
    s = c.session
    s[SESSION_KEY] = str(u.id)
    s.save()

    res = c.post(f"/en/mint/{coin.id}", data={"amount": 10})
    assert res.status_code in (301, 302)
    loc = res["Location"]
    assert f"account_id={coin.issuer_account_id}" in loc


@pytest.mark.django_db
def test_transfer_prefills_from_account_with_current():
    u = User.objects.create(password_hash=hash_password("x"))
    user_acc = Account.objects.create(kind="USER")
    AccountMember.objects.create(account=user_acc, user=u, role="owner")
    coin = create_coin(str(u.id), "DemoY", None)

    c = Client()
    s = c.session
    s[SESSION_KEY] = str(u.id)
    s.save()

    # Simulate navigating from home with issuer selected
    res = c.get(f"/en/?account_id={coin.issuer_account_id}")
    assert res.status_code == 200

    # Visit transfer; expect from_account preselected to issuer id via query param in nav link
    res = c.get(f"/en/transfer?from_account={coin.issuer_account_id}")
    body = res.content.decode("utf-8")
    assert f'value="{coin.issuer_account_id}" selected' in body
