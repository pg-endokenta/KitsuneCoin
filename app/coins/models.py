from __future__ import annotations

import uuid
from django.db import models
from django.utils import timezone

from app.accounts.models import Account


class Coin(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    issuer_account = models.OneToOneField(
        Account, on_delete=models.PROTECT, related_name="issued_coin"
    )
    name = models.TextField()
    decimals = models.SmallIntegerField(default=0)
    supply_cap = models.BigIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self) -> str:  # pragma: no cover
        return f"Coin<{self.name}>"
