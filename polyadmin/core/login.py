from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

LOGIN_PATH = "/login"
LOGOUT_PATH = "/logout"
LOCALE_PATH = "/locale"

NEXT_QUERY_PARAM = "next"


@runtime_checkable
class LoginBackend(Protocol):
    def verify_credentials(self, request: Any, identifier: str, password: str) -> Any:
        # Must compare in constant time and not tell "no such user" from "wrong password".
        ...

    def begin_session(self, request: Any, principal: Any, response: Any) -> None:
        # `response` is the redirect about to be sent, so a cookie-backed backend can set its cookie on it.
        ...

    def end_session(self, request: Any, response: Any) -> None:
        ...


def safe_next_url(next_url: str | None, base_path: str) -> str:
    if not next_url or not next_url.startswith("/"):
        return base_path
    # "//evil.example" is a scheme-relative URL, not a path.
    if next_url[1:2] in ("/", "\\"):
        return base_path
    # Rejected, not normalised: some browsers fold "\" into "/".
    if "\\" in next_url:
        return base_path
    if not _is_under_base_path(next_url, base_path):
        return base_path
    return next_url


def _is_under_base_path(path: str, base_path: str) -> bool:
    # "/adminutes" must not pass for "/admin".
    trimmed = base_path.rstrip("/")
    if trimmed in ("", "/"):
        return True
    if not path.startswith(trimmed):
        return False
    return len(path) == len(trimmed) or path[len(trimmed)] in ("/", "?")
