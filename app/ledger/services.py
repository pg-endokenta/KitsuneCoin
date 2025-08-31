from __future__ import annotations

import re
from typing import Optional

from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone

from app.accounts.models import Account, AccountMember, Role, User, has_role_at_least
from app.coins.models import Coin
from .models import Transaction, WalletBalance

DEFAULT_SUPPLY_CAP = 1_000_000


@transaction.atomic
def create_coin(owner_user_id: str, name: str, supply_cap: Optional[int]) -> Coin:
    owner = User.objects.select_for_update().get(id=owner_user_id)

    issuer = Account.objects.create(kind="ISSUER")
    AccountMember.objects.create(account=issuer, user=owner, role="owner")

    coin = Coin.objects.create(
        issuer_account=issuer,
        name=name,
        decimals=0,
        supply_cap=DEFAULT_SUPPLY_CAP if supply_cap is None else supply_cap,
    )
    # Initialize issuer balance row
    WalletBalance.objects.get_or_create(account=issuer, coin=coin, defaults={"balance": 0})
    return coin


def _require_member(user_id: str, account: Account, min_role: Role) -> AccountMember:
    try:
        m = AccountMember.objects.select_related("user").get(account=account, user_id=user_id)
    except AccountMember.DoesNotExist:
        raise PermissionError("not a member of account")
    if not has_role_at_least(m.role, min_role):
        raise PermissionError("insufficient role")
    return m


@transaction.atomic
def mint(coin_id: str, actor_user_id: str, amount: int, memo: Optional[str] = None) -> Transaction:
    if amount <= 0:
        raise ValueError("amount must be positive")
    coin = Coin.objects.select_related("issuer_account").select_for_update().get(id=coin_id)

    issuer = coin.issuer_account
    _require_member(actor_user_id, issuer, "manager")  # owner or manager

    # Supply cap check
    if coin.supply_cap is not None:
        # Compute current supply as sum of all balances for coin
        current_supply = (
            WalletBalance.objects.filter(coin=coin).aggregate(total=Sum("balance"))["total"] or 0
        )
        if current_supply + amount > coin.supply_cap:
            raise ValueError("supply cap exceeded")

    # Lock issuer balance row
    wb = WalletBalance.objects.select_for_update().filter(
        account=issuer, coin=coin
    ).first() or WalletBalance.objects.create(account=issuer, coin=coin, balance=0)
    wb.balance = F("balance") + amount
    wb.updated_at = timezone.now()
    wb.save(update_fields=["balance", "updated_at"])

    tx = Transaction.objects.create(
        coin=coin,
        from_account=None,
        to_account=issuer,
        kind="MINT",
        amount=amount,
        memo=memo,
    )
    return tx


@transaction.atomic
def transfer(
    coin_id: str,
    actor_user_id: str,
    from_account_id: str,
    to_account_id: str,
    amount: int,
    memo: Optional[str] = None,
) -> Transaction:
    if amount <= 0:
        raise ValueError("amount must be positive")
    if from_account_id == to_account_id:
        raise ValueError("from and to must differ")

    coin = Coin.objects.get(id=coin_id)
    from_acc = Account.objects.get(id=from_account_id)
    to_acc = Account.objects.get(id=to_account_id)

    _require_member(actor_user_id, from_acc, "operator")

    # Ensure rows exist and perform atomic debit then credit using conditional updates.
    # Create or fetch with row-level lock when supported.
    from_wb, _ = WalletBalance.objects.select_for_update().get_or_create(
        account=from_acc, coin=coin, defaults={"balance": 0}
    )
    to_wb, _ = WalletBalance.objects.select_for_update().get_or_create(
        account=to_acc, coin=coin, defaults={"balance": 0}
    )

    # Atomic conditional debit: only proceed if sufficient funds
    updated = WalletBalance.objects.filter(pk=from_wb.pk, balance__gte=amount).update(
        balance=F("balance") - amount, updated_at=timezone.now()
    )
    if updated == 0:
        raise ValueError("insufficient balance")

    # Credit destination atomically
    WalletBalance.objects.filter(pk=to_wb.pk).update(
        balance=F("balance") + amount, updated_at=timezone.now()
    )

    tx = Transaction.objects.create(
        coin=coin,
        from_account=from_acc,
        to_account=to_acc,
        kind="TRANSFER",
        amount=amount,
        memo=memo,
    )
    return tx
