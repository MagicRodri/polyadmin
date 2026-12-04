from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi import Request, Response
from fastapi.routing import APIRoute

from polyadmin.core._async import maybe_await
from polyadmin.core.csrf import safe_redirect_path
from polyadmin.contrib.fastapi.csrf import make_csrf_route
from polyadmin.contrib.fastapi.responses import redirect
from polyadmin.i18n import I18n, use_locale

LOCALE_COOKIE_NAME = "admin_locale"
LOCALE_FORM_FIELD = "locale"
LOCALE_COOKIE_MAX_AGE = 365 * 24 * 60 * 60

_UNSET = object()


def cached_principal(admin: Any, request: Request) -> Any:
    # Resolving the locale may already have asked.
    if admin.authenticator is None:
        return None
    cached = getattr(request.state, "principal_cache", _UNSET)
    if cached is _UNSET:
        cached = admin.authenticator.authenticate(request)
        request.state.principal_cache = cached
    return cached


async def acached_principal(admin: Any, request: Request) -> Any:
    # Shares principal_cache with cached_principal, so whichever runs first answers for both.
    if admin.authenticator is None:
        return None
    cached = getattr(request.state, "principal_cache", _UNSET)
    if cached is _UNSET:
        cached = await maybe_await(admin.authenticator.authenticate(request))
        request.state.principal_cache = cached
    return cached


def switcher_on(admin: Any, i18n: I18n) -> bool:
    return bool(admin.locale_switcher) and len(i18n.supported) > 1


def resolve_request_locale(admin: Any, i18n: I18n, request: Request) -> str:
    # The cookie counts only while the switcher is on; otherwise nothing could change it.
    resolver = None
    if admin.locale_resolver is not None:

        def resolver() -> str | None:
            return admin.locale_resolver(request, cached_principal(admin, request))

    cookie = request.cookies.get(LOCALE_COOKIE_NAME) if switcher_on(admin, i18n) else None
    return i18n.resolve(cookie, resolver, request.headers.get("accept-language"))


def make_admin_route(admin: Any, base_path: str, i18n: I18n, renderer: Any) -> type[APIRoute]:
    # A route class, not a dependency, so the context variable is set for the handler's whole execution.
    csrf_route = make_csrf_route(admin, base_path)

    class AdminRoute(csrf_route):
        def get_route_handler(self) -> Callable:
            inner = super().get_route_handler()

            async def handler(request: Request) -> Response:
                locale = resolve_request_locale(admin, i18n, request)
                request.state.locale = locale
                request.state.renderer = renderer
                with use_locale(locale, i18n.translator):
                    return await inner(request)

            return handler

    return AdminRoute


def build_locale_handler(i18n: I18n, base_path: str) -> Callable:
    # Unsupported values are ignored: the redirect is the same either way.
    async def handler(request: Request) -> Response:
        form = await request.form()
        root = base_path or "/"
        target = safe_redirect_path(request.headers.get("referer"), request.url.netloc, base_path, root)
        response = redirect(request, target)
        locale = i18n.match(form.get(LOCALE_FORM_FIELD))
        if locale:
            response.set_cookie(
                LOCALE_COOKIE_NAME,
                locale,
                max_age=LOCALE_COOKIE_MAX_AGE,
                path=base_path or "/",
                httponly=True,
                samesite="lax",
                secure=request.url.scheme == "https",
            )
        return response

    return handler
