from __future__ import annotations

from collections.abc import Callable

from fastapi import Request, Response
from fastapi.routing import APIRoute

from polyadmin.core.csrf import (
    CSRF_COOKIE_NAME,
    CSRF_FIELD_NAME,
    CSRF_HEADER_NAME,
    csrf_tokens_match,
    is_safe_method,
    new_csrf_token,
)
from polyadmin.contrib.fastapi.errors import csrf_failure


# A route class, not a dependency: FastAPI drops a dependency's headers from a response the handler returns itself.
def make_csrf_route(admin, base_path: str) -> type[APIRoute]:
    class CSRFRoute(APIRoute):
        def get_route_handler(self) -> Callable:
            original = super().get_route_handler()

            async def handler(request: Request) -> Response:
                cookie_token = request.cookies.get(CSRF_COOKIE_NAME)
                token = cookie_token or new_csrf_token()
                request.state.csrf_token = token

                if not admin.disable_csrf and not is_safe_method(request.method):
                    submitted = request.headers.get(CSRF_HEADER_NAME)
                    if not submitted:
                        # Starlette caches the parsed form, so the handler can still read it.
                        form = await request.form()
                        submitted = form.get(CSRF_FIELD_NAME)
                    # Against the cookie, not `token`, which falls back to a freshly minted value.
                    if not csrf_tokens_match(submitted, cookie_token):
                        response = csrf_failure(request, admin, base_path)
                        _decorate(response, token, cookie_token, request, base_path)
                        return response

                response = await original(request)
                _decorate(response, token, cookie_token, request, base_path)
                return response

            return handler

    return CSRFRoute


def _decorate(
    response: Response,
    token: str,
    cookie_token: str | None,
    request: Request,
    base_path: str,
) -> None:
    # The frame headers are unconditional: framing is a different attack from forgery.
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "frame-ancestors 'none'"
    if cookie_token is None:
        response.set_cookie(
            CSRF_COOKIE_NAME,
            token,
            path=base_path,
            httponly=True,
            samesite="lax",
            # Secure only over TLS so the example works on a LAN address; behind a proxy, forward X-Forwarded-Proto.
            secure=request.url.scheme == "https",
        )
