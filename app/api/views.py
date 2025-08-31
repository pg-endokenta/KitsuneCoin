from __future__ import annotations

from django.http import HttpRequest
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from app.accounts.middleware import SESSION_KEY
from app.accounts.models import Account, AccountMember, User, account_display_name
from app.accounts.passwords import hash_password, verify_password
from app.coins.models import Coin
from app.ledger.models import Transaction, WalletBalance
from app.ledger.services import create_coin, mint, transfer
from .serializers import (
    CreateCoinSerializer,
    LoginSerializer,
    MintSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    TransferSerializer,
    TransactionsQuerySerializer,
    WalletQuerySerializer,
)


class RegisterView(APIView):
    def post(self, request: HttpRequest):
        s = RegisterSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        password = s.validated_data["password"]

        # Create user
        u = User.objects.create(password_hash=hash_password(password))
        # Create USER account and membership
        acc = Account.objects.create(kind="USER")
        AccountMember.objects.create(account=acc, user=u, role="owner")
        return Response({"uuid": str(u.id)}, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    def post(self, request: HttpRequest):
        s = LoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        uid = s.validated_data["uuid"]
        pwd = s.validated_data["password"]

        try:
            u = User.objects.get(id=uid, is_active=True)
        except User.DoesNotExist:
            return Response({"detail": "invalid credentials"}, status=400)
        if not verify_password(pwd, u.password_hash):
            return Response({"detail": "invalid credentials"}, status=400)

        request.session[SESSION_KEY] = str(u.id)
        return Response({"ok": True})


class ProfileView(APIView):
    def post(self, request: HttpRequest):
        uid = request.session.get(SESSION_KEY)
        if not uid:
            return Response({"detail": "unauthorized"}, status=401)
        s = ProfileUpdateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        from app.accounts.models import UserProfile

        name = s.validated_data["display_name"].strip()
        if UserProfile.objects.filter(user_id=uid).exists():
            prof = UserProfile.objects.get(user_id=uid)
            prof.display_name = name
            prof.save()
        else:
            prof = UserProfile.objects.create(user_id=uid, display_name=name)
        return Response({"display_name": prof.display_name})


class AccountListView(APIView):
    def get(self, request: HttpRequest):
        uid = request.session.get(SESSION_KEY)
        if not uid:
            return Response({"detail": "unauthorized"}, status=401)
        accounts = (
            Account.objects.filter(members__user_id=uid)
            .values("id", "kind", "created_at")
            .order_by("created_at")
        )
        return Response({"accounts": list(accounts)})


class CoinCreateView(APIView):
    def post(self, request: HttpRequest):
        uid = request.session.get(SESSION_KEY)
        if not uid:
            return Response({"detail": "unauthorized"}, status=401)
        s = CreateCoinSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        coin = create_coin(
            owner_user_id=uid,
            name=s.validated_data["name"],
            supply_cap=None,
        )
        return Response(
            {
                "coin": {
                    "id": str(coin.id),
                    "name": coin.name,
                    "supply_cap": coin.supply_cap,
                    "issuer_account_id": str(coin.issuer_account_id),
                },
                "issuer_account": {
                    "id": str(coin.issuer_account_id),
                    "kind": "ISSUER",
                },
            },
            status=201,
        )


class MintView(APIView):
    def post(self, request: HttpRequest, coin_id):
        uid = request.session.get(SESSION_KEY)
        if not uid:
            return Response({"detail": "unauthorized"}, status=401)
        s = MintSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        tx = mint(str(coin_id), uid, s.validated_data["amount"], s.validated_data.get("memo"))
        return Response({"tx_id": str(tx.id)}, status=201)


class TransferView(APIView):
    def post(self, request: HttpRequest):
        uid = request.session.get(SESSION_KEY)
        if not uid:
            return Response({"detail": "unauthorized"}, status=401)
        s = TransferSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        tx = transfer(
            str(s.validated_data["coin_id"]),
            uid,
            str(s.validated_data["from_account"]),
            str(s.validated_data["to_account"]),
            s.validated_data["amount"],
            s.validated_data.get("memo"),
        )
        return Response({"tx_id": str(tx.id)}, status=201)


class WalletView(APIView):
    def get(self, request: HttpRequest):
        uid = request.session.get(SESSION_KEY)
        if not uid:
            return Response({"detail": "unauthorized"}, status=401)
        qs = WalletQuerySerializer(data=request.query_params)
        qs.is_valid(raise_exception=True)
        account_id = qs.validated_data["account_id"]
        # Ensure requester is a member
        if not AccountMember.objects.filter(account_id=account_id, user_id=uid).exists():
            return Response({"detail": "forbidden"}, status=403)
        balances = (
            WalletBalance.objects.filter(account_id=account_id)
            .select_related("coin")
            .values(
                "coin_id",
                "coin__name",
                "balance",
                "updated_at",
            )
        )
        return Response({"balances": list(balances)})


class TransactionsView(APIView):
    def get(self, request: HttpRequest):
        uid = request.session.get(SESSION_KEY)
        if not uid:
            return Response({"detail": "unauthorized"}, status=401)
        qs = TransactionsQuerySerializer(data=request.query_params)
        qs.is_valid(raise_exception=True)
        account_id = str(qs.validated_data["account_id"])
        limit = qs.validated_data["limit"]
        # Ensure membership
        if not AccountMember.objects.filter(account_id=account_id, user_id=uid).exists():
            return Response({"detail": "forbidden"}, status=403)
        txs = (
            Transaction.objects.select_related("from_account", "to_account")
            .filter(models.Q(to_account_id=account_id) | models.Q(from_account_id=account_id))
            .order_by("-created_at")[:limit]
        )
        data = []
        for t in txs:
            data.append(
                {
                    "id": str(t.id),
                    "coin_id": str(t.coin_id),
                    "kind": t.kind,
                    "from_account": str(t.from_account_id) if t.from_account_id else None,
                    "from_name": account_display_name(t.from_account)
                    if t.from_account_id
                    else None,
                    "to_account": str(t.to_account_id),
                    "to_name": account_display_name(t.to_account),
                    "amount": t.amount,
                    "memo": t.memo,
                    "created_at": t.created_at,
                }
            )
        return Response({"transactions": data})
