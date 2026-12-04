from __future__ import annotations

from typing import Any
from urllib.parse import quote

from fastapi import Request
from fastapi.responses import Response

from polyadmin.core.admin import Admin
from polyadmin.core.login import LOGIN_PATH, NEXT_QUERY_PARAM
from polyadmin.core.model_admin import ModelAdmin
from polyadmin.core.permissions import compute_permissions
from polyadmin.contrib.fastapi.errors import forbidden, unauthenticated
from polyadmin.contrib.fastapi.locale import acached_principal
from polyadmin.contrib.fastapi.responses import redirect


async def authorize(
    admin: Admin, request: Request, base_path: str, permission: str, resource: Any = None
) -> tuple[Any, Response | None]:
    # Forbidden never redirects: the visitor is signed in and may simply not do this.
    principal = None
    if admin.authenticator is not None:
        principal = await acached_principal(admin, request)
        if principal is None:
            if admin.login_backend is None:
                return None, unauthenticated(request, admin, base_path)
            # Not a bare 303: an htmx request would swap it in as content.
            return None, redirect(request, login_url(base_path, _requested_url(request)))

    if admin.authorizer is not None and not admin.authorizer.can(principal, permission, resource):
        return None, forbidden(request, admin, base_path)

    return principal, None


def login_url(base_path: str, next_url: str = "") -> str:
    target = f"{base_path}{LOGIN_PATH}"
    if not next_url:
        return target
    return f"{target}?{NEXT_QUERY_PARAM}={quote(next_url, safe='')}"


def _requested_url(request: Request) -> str:
    target = request.url.path
    if request.url.query:
        target += f"?{request.url.query}"
    return target


def authorize_object(admin: Admin, principal: Any, permission: str, obj: Any) -> bool:
    # The coarse check runs before the fetch so an unauthorized principal never costs a lookup.
    if admin.authorizer is None:
        return True
    return admin.authorizer.can(principal, permission, obj)
