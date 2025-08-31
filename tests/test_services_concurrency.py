from __future__ import annotations

import threading
import time
import uuid as uuidlib
import pytest

from app.accounts.models import Account, AccountMember, User
from app.accounts.passwords import hash_password
from app.ledger.models import WalletBalance, Transaction
from app.ledger.services import create_coin, mint, transfer


@pytest.mark.django_db(transaction=True)
def test_concurrent_transfers_maintain_consistency():
    # Setup: owner user + coin + issuer balance 100
    user = User.objects.create(password_hash=hash_password("pw"))
    # Needed for owner to have a USER account as well
    user_acc = Account.objects.create(kind="USER")
    AccountMember.objects.create(account=user_acc, user=user, role="owner")

    coin = create_coin(str(user.id), "Stress Coin", None)
    mint(str(coin.id), str(user.id), 100)

    # Receiver account
    recv_user = User.objects.create(password_hash=hash_password("pw"))
    recv_acc = Account.objects.create(kind="USER")
    AccountMember.objects.create(account=recv_acc, user=recv_user, role="owner")

    from_id = str(coin.issuer_account_id)
    to_id = str(recv_acc.id)

    results: list[str] = []
    errors: list[Exception] = []

    def worker():
        try:
            tx = transfer(str(coin.id), str(user.id), from_id, to_id, 80)
            results.append(str(tx.id))
        except Exception as e:  # noqa: BLE001 - intentional for test
            errors.append(e)

    t1 = threading.Thread(target=worker)
    t2 = threading.Thread(target=worker)
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    # Exactly one should succeed due to insufficient funds for the second
    assert len(results) == 1
    assert len(errors) == 1

    # Balances reflect a single successful transfer of 80
    issuer_wb = WalletBalance.objects.get(account_id=coin.issuer_account_id, coin_id=coin.id)
    recv_wb = WalletBalance.objects.get(account_id=recv_acc.id, coin_id=coin.id)
    assert issuer_wb.balance == 20
    assert recv_wb.balance == 80

    # Only one TRANSFER recorded for the coin
    assert Transaction.objects.filter(coin_id=coin.id, kind="TRANSFER").count() == 1
