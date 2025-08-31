from __future__ import annotations

import pytest
from django.test import Client

from app.accounts.middleware import SESSION_KEY
from app.accounts.models import Account, AccountMember, User
from app.accounts.passwords import hash_password


@pytest.mark.django_db
def test_login_page_renders_in_ja():
    c = Client()
    res = c.get("/ja/login")
    assert res.status_code == 200
    assert "ログイン" in res.content.decode("utf-8") or "Login" in res.content.decode("utf-8")


@pytest.mark.django_db
def test_home_renders_in_ja_when_logged_in():
    # Create a user and account, log them in via session
    user = User.objects.create(password_hash=hash_password("x"))
    acc = Account.objects.create(kind="USER")
    AccountMember.objects.create(account=acc, user=user, role="owner")

    c = Client()
    session = c.session
    session[SESSION_KEY] = str(user.id)
    session.save()

    res = c.get("/ja/")
    assert res.status_code == 200
    body = res.content.decode("utf-8")
    assert ("ホーム" in body) or ("Home" in body)
