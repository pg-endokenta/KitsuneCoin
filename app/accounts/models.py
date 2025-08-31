from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Literal

from django.db import models
from django.utils import timezone


Role = Literal["owner", "manager", "operator", "viewer"]


class User(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    password_hash = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self) -> str:  # pragma: no cover - debug aid
        return f"User<{self.id}>"


class UserProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    display_name = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        self.updated_at = timezone.now()
        return super().save(*args, **kwargs)


class Account(models.Model):
    KIND_CHOICES = (
        ("USER", "USER"),
        ("ISSUER", "ISSUER"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self) -> str:  # pragma: no cover
        return f"Account<{self.kind}:{self.id}>"


class AccountMember(models.Model):
    ROLE_CHOICES = (
        ("owner", "owner"),
        ("manager", "manager"),
        ("operator", "operator"),
        ("viewer", "viewer"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=16, choices=ROLE_CHOICES)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["account", "user"], name="uniq_account_user"),
        ]

    def __str__(self) -> str:  # pragma: no cover
        return f"Member<{self.user_id}@{self.account_id}:{self.role}>"


# Simple helper for role weights
ROLE_WEIGHT = {
    "viewer": 0,
    "operator": 1,
    "manager": 2,
    "owner": 3,
}


def has_role_at_least(member_role: Role, required: Role) -> bool:
    return ROLE_WEIGHT[member_role] >= ROLE_WEIGHT[required]


def account_display_name(account: Account) -> str:
    """Return a human-friendly name for an account based on its members.

    Prefers an 'owner' member's profile display name; falls back to any member's
    profile name; finally falls back to the member's UUID string, or account id.
    """
    members = list(account.members.select_related("user__profile").all())
    # Prefer owner
    selected = next((m for m in members if m.role == "owner"), None) or (
        members[0] if members else None
    )
    if selected:
        prof = getattr(selected.user, "profile", None)
        if prof and prof.display_name:
            return prof.display_name
        return str(selected.user_id)
    return str(account.id)
