from __future__ import annotations

import json
from typing import Any
from urllib.parse import quote

from fastapi import Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse

from polyadmin.core.action import Download

_FLASH_COOKIE = "admin_messages"


def is_htmx_request(request: Request) -> bool:
    return request.headers.get("HX-Request") == "true"


def set_flash(response: Response, level: str, text: str) -> None:
    response.set_cookie(
        _FLASH_COOKIE,
        json.dumps([{"level": level, "text": text}]),
        max_age=10,
        httponly=True,
        samesite="lax",
    )


def pop_flash(request: Request) -> list[dict[str, Any]]:
    # Callers clear the cookie once they know the messages were consumed.
    raw = request.cookies.get(_FLASH_COOKIE)
    if not raw:
        return []
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return []


def clear_flash(response: Response) -> None:
    response.delete_cookie(_FLASH_COOKIE)


def redirect(request: Request, url: str) -> Response:
    # htmx would swap a redirected response in as content, so it gets HX-Redirect.
    if is_htmx_request(request):
        response = HTMLResponse("", status_code=200)
        response.headers["HX-Redirect"] = url
        return response
    return RedirectResponse(url, status_code=303)


def content_disposition(filename: str) -> str:
    fallback = "".join(ch for ch in filename if 0x20 <= ord(ch) < 0x7F and ch not in '"\\') or "download"
    return f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename, safe='!#$&+.^_`|~-')}"


def download_response(download: Download) -> Response:
    headers = {"Content-Disposition": content_disposition(download.filename)}
    if download.stream is not None:
        return StreamingResponse(download.stream, media_type=download.content_type, headers=headers)
    return Response(download.content, media_type=download.content_type, headers=headers)
