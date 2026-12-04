from __future__ import annotations

import hmac
import secrets
from urllib.parse import urlsplit

# Shared with the Go implementation; renaming one breaks every form in the other.
CSRF_COOKIE_NAME = "admin_csrf"
CSRF_HEADER_NAME = "X-CSRF-Token"
CSRF_FIELD_NAME = "_csrf"

_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def is_safe_method(method: str) -> bool:
    return method.upper() in _SAFE_METHODS


def csrf_tokens_match(a: str | None, b: str | None) -> bool:
    # Empty on either side fails closed.
    if not a or not b:
        return False
    return hmac.compare_digest(a, b)


def safe_redirect_path(referer: str | None, host: str, base_path: str, fallback: str) -> str:
    if not referer:
        return fallback
    try:
        parsed = urlsplit(referer)
    except ValueError:
        return fallback
    # Also rejects protocol-relative "//evil.example/admin", which has a foreign netloc.
    if parsed.netloc and parsed.netloc != host:
        return fallback
    # Browsers read "//x" and "/\\x" as protocol-relative, and under a root mount they pass the base check.
    if parsed.path.startswith(("//", "/\\")):
        return fallback
    # "/adminX" must not pass for "/admin".
    if parsed.path != base_path and not parsed.path.startswith(base_path + "/"):
        return fallback
    return f"{parsed.path}?{parsed.query}" if parsed.query else parsed.path
