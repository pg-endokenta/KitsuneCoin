from __future__ import annotations

from django.contrib.auth.hashers import check_password, make_password


def hash_password(raw_password: str) -> str:
    return make_password(raw_password, hasher="argon2")


def verify_password(raw_password: str, encoded: str) -> bool:
    return check_password(raw_password, encoded)
