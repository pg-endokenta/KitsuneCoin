from __future__ import annotations

import uuid
from django.db import models
from django.utils import timezone

from app.accounts.models import Account
from app.coins.models import Coin


class WalletBalance(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="balances")
    coin = models.ForeignKey(Coin, on_delete=models.CASCADE, related_name="balances")
    balance = models.BigIntegerField(default=0)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["account", "coin"], name="uniq_account_coin"),
        ]


class Transaction(models.Model):
    KIND_CHOICES = (
        ("MINT", "MINT"),
        ("TRANSFER", "TRANSFER"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    coin = models.ForeignKey(Coin, on_delete=models.CASCADE, related_name="transactions")
    from_account = models.ForeignKey(
        Account, on_delete=models.SET_NULL, null=True, blank=True, related_name="outgoing"
    )
    to_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="incoming")
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    amount = models.BigIntegerField()
    memo = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
