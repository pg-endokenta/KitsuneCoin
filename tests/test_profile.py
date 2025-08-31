from __future__ import annotations

import pytest
from django.test import Client

from app.accounts.middleware import SESSION_KEY
from app.accounts.models import Account, AccountMember, User
from app.accounts.passwords import hash_password


@pytest.mark.django_db
def test_web_profile_update_and_header_shows_name():
    u = User.objects.create(password_hash=hash_password("x"))
    acc = Account.objects.create(kind="USER")
    AccountMember.objects.create(account=acc, user=u, role="owner")

    c = Client()
    s = c.session
    s[SESSION_KEY] = str(u.id)
    s.save()

    res = c.post("/en/profile", data={"display_name": "Alice"})
    assert res.status_code in (301, 302)

    res = c.get("/en/")
    assert "Alice" in res.content.decode("utf-8")


@pytest.mark.django_db
def test_api_profile_update():
    c = Client()
    # register + login
    res = c.post("/api/auth/register", data={"password": "pw12345"})
    assert res.status_code == 201
    uuid = res.json()["uuid"]
    c.post("/api/auth/login", data={"uuid": uuid, "password": "pw12345"})

    # update profile
    res = c.post("/api/profile", data={"display_name": "Bob"})
    assert res.status_code == 200
    assert res.json()["display_name"] == "Bob"
