from __future__ import annotations

from functools import lru_cache
from typing import Any

from fastapi import Request
from fastapi.responses import HTMLResponse

from polyadmin.contrib.fastapi.responses import is_htmx_request
from polyadmin.i18n import N_, gettext

FORBIDDEN = (N_("Permission denied"), N_("Your account doesn't have permission to do that."))
NOT_FOUND = (N_("Not found"), N_("That record doesn't exist, or it was deleted."))
UNAUTHENTICATED = (N_("Sign-in required"), N_("You need to be signed in to view this page."))
CSRF_FAILED = (
    N_("Security check failed"),
    N_("This page expired before the form was submitted. Reload and try again."),
)


@lru_cache(maxsize=1)
def _renderer():
    # Imported here to avoid an import cycle with templating.py.
    from polyadmin.templating import Renderer

    return Renderer()


def error_response(
    request: Request,
    admin: Any,
    base_path: str,
    status: int,
    title: str,
    message: str,
) -> HTMLResponse:
    # An htmx request gets just the alert: a whole document swapped into a table cell is nonsense.
    context = {
        "site_title": gettext(getattr(admin, "site_title", "") or "PolyAdmin"),
        "status": status,
        "title": gettext(title),
        "message": gettext(message),
        "home_url": "" if status == 401 else base_path,
    }
    template = (
        "admin/components/error_fragment.html" if is_htmx_request(request) else "admin/error.html"
    )
    try:
        renderer = getattr(request.state, "renderer", None) or _renderer()
        html = renderer.render(template, context)
    except Exception:  # noqa: BLE001
        # An ugly 403 beats a blank 500 that hides the real failure.
        return HTMLResponse(message, status_code=status)
    return HTMLResponse(html, status_code=status)


def forbidden(request: Request, admin: Any, base_path: str) -> HTMLResponse:
    return error_response(request, admin, base_path, 403, *FORBIDDEN)


def not_found(request: Request, admin: Any, base_path: str) -> HTMLResponse:
    return error_response(request, admin, base_path, 404, *NOT_FOUND)


def unauthenticated(request: Request, admin: Any, base_path: str) -> HTMLResponse:
    return error_response(request, admin, base_path, 401, *UNAUTHENTICATED)


def csrf_failure(request: Request, admin: Any, base_path: str) -> HTMLResponse:
    return error_response(request, admin, base_path, 403, *CSRF_FAILED)
