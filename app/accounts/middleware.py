from __future__ import annotations

from typing import Optional

from django.http import HttpRequest

from .models import User


SESSION_KEY = "uid"


class SimpleAuthMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest):
        request.user_obj = get_session_user(request)
        return self.get_response(request)


def get_session_user(request: HttpRequest) -> Optional[User]:
    uid = request.session.get(SESSION_KEY)
    if not uid:
        return None
    try:
        return User.objects.get(id=uid, is_active=True)
    except User.DoesNotExist:
        return None
