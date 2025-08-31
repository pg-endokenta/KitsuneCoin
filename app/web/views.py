from __future__ import annotations

from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import render, redirect
from django.urls import reverse
import uuid as uuidlib

from app.accounts.middleware import SESSION_KEY, get_session_user
from app.accounts.passwords import hash_password, verify_password
from app.accounts.models import Account, AccountMember, User, account_display_name
from django.db import models
from app.coins.models import Coin
from app.ledger.models import Transaction, WalletBalance
from app.ledger.services import create_coin, mint, transfer


def register(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        # Enforce unmodifiable UUID by using the one stored in session
        session_uuid = (request.session.get("reg_uuid") or "").strip()
        raw_uuid = session_uuid or (request.POST.get("uuid") or "").strip()
        try:
            user_uuid = uuidlib.UUID(raw_uuid)
        except Exception:
            return render(
                request,
                "web/auth_register.html",
                {"error": "Invalid UUID", "uuid": raw_uuid or str(uuidlib.uuid4())},
            )
        password = request.POST.get("password", "")
        if not password:
            return render(
                request,
                "web/auth_register.html",
                {"error": "Password required", "uuid": str(user_uuid)},
            )
        # Create user with provided UUID so browsers can save credentials
        u = User.objects.create(id=user_uuid, password_hash=hash_password(password))
        acc = Account.objects.create(kind="USER")
        AccountMember.objects.create(account=acc, user=u, role="owner")
        # Clear the one-time UUID from session once used
        request.session.pop("reg_uuid", None)
        # Redirect to login with UUID prefilled
        return redirect(f"{reverse('web:login')}?uuid={u.id}")
    # GET: pre-generate UUID and present it as username for password managers
    pre_uuid = str(uuidlib.uuid4())
    request.session["reg_uuid"] = pre_uuid
    return render(request, "web/auth_register.html", {"uuid": pre_uuid})


def login_view(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        uuid = request.POST.get("uuid")
        password = request.POST.get("password")
        try:
            u = User.objects.get(id=uuid, is_active=True)
        except Exception:
            return render(
                request, "web/auth_login.html", {"error": "invalid credentials", "uuid": uuid}
            )
        if not verify_password(password or "", u.password_hash):
            return render(
                request, "web/auth_login.html", {"error": "invalid credentials", "uuid": uuid}
            )
        request.session[SESSION_KEY] = str(u.id)
        return redirect("web:home")
    # GET: allow prefill via query param
    prefill_uuid = request.GET.get("uuid")
    return render(request, "web/auth_login.html", {"uuid": prefill_uuid})


def logout_view(request: HttpRequest) -> HttpResponse:
    request.session.flush()
    return redirect("web:login")


def profile(request: HttpRequest) -> HttpResponse:
    user = get_session_user(request)
    if not user:
        return redirect("web:login")
    display_name = getattr(getattr(user, "profile", None), "display_name", "")
    if request.method == "POST":
        new_name = (request.POST.get("display_name") or "").strip()
        from app.accounts.models import UserProfile

        if new_name:
            if hasattr(user, "profile"):
                user.profile.display_name = new_name
                user.profile.save()
            else:
                UserProfile.objects.create(user=user, display_name=new_name)
            return redirect("web:home")
        else:
            return render(
                request, "web/profile.html", {"error": "Name is required", "display_name": new_name}
            )
    return render(request, "web/profile.html", {"display_name": display_name})


def _get_current_account(request: HttpRequest):
    uid = request.session.get(SESSION_KEY)
    if not uid:
        return None
    acc_id = request.GET.get("account_id")
    if acc_id and AccountMember.objects.filter(account_id=acc_id, user_id=uid).exists():
        return Account.objects.get(id=acc_id)
    # default: first account
    mem = AccountMember.objects.filter(user_id=uid).order_by("created_at").first()
    return mem.account if mem else None


def home(request: HttpRequest) -> HttpResponse:
    user = get_session_user(request)
    if not user:
        return redirect("web:login")
    accounts = Account.objects.filter(members__user_id=user.id).order_by("created_at")
    current = _get_current_account(request)
    balances = []
    txs = []
    if current:
        balances = (
            WalletBalance.objects.filter(account=current)
            .select_related("coin")
            .order_by("coin__name")
        )
        txs = (
            Transaction.objects.select_related("coin", "from_account", "to_account")
            .filter(models.Q(to_account=current) | models.Q(from_account=current))
            .order_by("-created_at")[:50]
        )
        for t in txs:
            t.from_name = account_display_name(t.from_account) if t.from_account_id else None
            t.to_name = account_display_name(t.to_account)
    return render(
        request,
        "web/home.html",
        {
            "accounts": accounts,
            "current": current,
            "balances": balances,
            "transactions": txs,
        },
    )


def coin_create(request: HttpRequest) -> HttpResponse:
    user = get_session_user(request)
    if not user:
        return redirect("web:login")
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        try:
            coin = create_coin(str(user.id), name, None)
            # After creating a coin, jump to the issuer account to show balances
            return redirect(f"{reverse('web:home')}?account_id={coin.issuer_account_id}")
        except Exception as e:
            return render(
                request,
                "web/coin_create.html",
                {"error": str(e), "form": {"name": name}},
            )
    return render(request, "web/coin_create.html", {"form": {}})


def mint_view(request: HttpRequest, coin_id) -> HttpResponse:
    user = get_session_user(request)
    if not user:
        return redirect("web:login")
    coin = Coin.objects.get(id=coin_id)
    if request.method == "POST":
        amount = int(request.POST.get("amount", "0"))
        memo = request.POST.get("memo") or None
        try:
            mint(str(coin.id), str(user.id), amount, memo)
            # Redirect to home focused on issuer account to immediately show minted balance
            return redirect(f"{reverse('web:home')}?account_id={coin.issuer_account_id}")
        except Exception as e:
            return render(request, "web/mint.html", {"coin": coin, "error": str(e)})
    return render(request, "web/mint.html", {"coin": coin})


def transfer_view(request: HttpRequest) -> HttpResponse:
    user = get_session_user(request)
    if not user:
        return redirect("web:login")
    accounts = Account.objects.filter(members__user_id=user.id).order_by("created_at")
    for a in accounts:
        try:
            a.display_name = account_display_name(a)
        except Exception:
            a.display_name = str(a.id)
    coins = (
        Coin.objects.filter(balances__account__members__user_id=user.id).distinct().order_by("name")
    )
    selected_from_id = request.GET.get("from_account")
    selected_coin_id = request.GET.get("coin_id")
    if not selected_from_id:
        current = _get_current_account(request)
        selected_from_id = str(current.id) if current else None
    if request.method == "POST":
        coin_id = request.POST.get("coin_id")
        from_account = request.POST.get("from_account")
        to_account = request.POST.get("to_account")
        amount = int(request.POST.get("amount", "0"))
        memo = request.POST.get("memo") or None
        try:
            transfer(coin_id, str(user.id), from_account, to_account, amount, memo)
            return redirect("web:home")
        except Exception as e:
            return render(
                request,
                "web/transfer.html",
                {
                    "accounts": accounts,
                    "coins": coins,
                    "error": str(e),
                    "selected_from_id": selected_from_id,
                    "selected_coin_id": selected_coin_id,
                },
            )
    return render(
        request,
        "web/transfer.html",
        {
            "accounts": accounts,
            "coins": coins,
            "selected_from_id": selected_from_id,
            "selected_coin_id": selected_coin_id,
        },
    )
