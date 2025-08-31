from __future__ import annotations

from functools import wraps
from typing import Callable

from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.urls import reverse


def require_login(view: Callable[[HttpRequest], HttpResponse]):
    @wraps(view)
    def wrapper(request: HttpRequest, *args, **kwargs):
        if getattr(request, "user_obj", None) is None:
            return HttpResponseRedirect(reverse("web:login"))
        return view(request, *args, **kwargs)

    return wrapper
