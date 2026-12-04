from __future__ import annotations

import logging

from fastapi import Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from polyadmin.core._async import maybe_await
from polyadmin.core.admin import Admin
from polyadmin.core.login import NEXT_QUERY_PARAM, safe_next_url
from polyadmin.contrib.fastapi.locale import acached_principal
from polyadmin.contrib.fastapi.responses import redirect
from polyadmin.i18n import N_, gettext
from polyadmin.templating import Renderer

logger = logging.getLogger("polyadmin")

# One message for both: telling them apart turns the form into an account enumerator.
INVALID_CREDENTIALS = N_("That username or email and password don't match an account.")
SIGNED_OUT = N_("You have been signed out.")
SESSION_FAILED = N_("Sign-in could not be completed. Please try again.")


def build_login_handlers(admin: Admin, renderer: Renderer, base_path: str):
    # Runs unauthenticated: requiring a session to reach the page that creates one is a loop.
    def _page(request: Request, *, identifier: str = "", error: str = "", notice: str = "", status: int = 200) -> HTMLResponse:
        html = renderer.render_login(
            admin,
            csrf_token=request.state.csrf_token,
            identifier=identifier,
            error=error,
            notice=notice,
            base_path=base_path,
        )
        return HTMLResponse(html, status_code=status)

    async def login_get(request: Request) -> Response:
        if await acached_principal(admin, request) is not None:
            return RedirectResponse(
                safe_next_url(request.query_params.get(NEXT_QUERY_PARAM), base_path), status_code=303
            )
        notice = gettext(SIGNED_OUT) if request.query_params.get("signedout") == "1" else ""
        return _page(request, notice=notice)

    async def login_post(request: Request) -> Response:
        form = await request.form()
        identifier = str(form.get("identifier") or "")
        password = str(form.get("password") or "")
        next_url = safe_next_url(request.query_params.get(NEXT_QUERY_PARAM), base_path)

        principal = await maybe_await(admin.login_backend.verify_credentials(request, identifier, password))
        if principal is None:
            # 401 so a log or rate limiter in front sees the failure.
            return _page(request, identifier=identifier, error=gettext(INVALID_CREDENTIALS), status=401)

        response = RedirectResponse(next_url, status_code=303)
        try:
            # Starlette has no current response, so the backend gets this one to set its cookie on.
            await maybe_await(admin.login_backend.begin_session(request, principal, response))
        except Exception as exc:  # noqa: BLE001
            # Not signed in, so not told otherwise; logged for the operator.
            logger.warning("begin_session failed for %s: %s", principal.id, exc)
            return _page(request, identifier=identifier, error=gettext(SESSION_FAILED), status=500)
        return response

    return login_get, login_post


def build_logout_handler(admin: Admin, base_path: str):
    # POST-only: a GET logout can be triggered by any <img src>.
    async def logout(request: Request) -> Response:
        response = redirect(request, f"{base_path}/login?signedout=1")
        try:
            await maybe_await(admin.login_backend.end_session(request, response))
        except Exception as exc:  # noqa: BLE001
            logger.warning("end_session failed: %s", exc)
        return response

    return logout
