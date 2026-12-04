from __future__ import annotations

import hashlib
import hmac
import logging
import os
import secrets
import time
from dataclasses import dataclass
from typing import Any

from polyadmin.core.auth import Principal
from polyadmin.core.authorization import DASHBOARD_VIEW

logger = logging.getLogger("example")

SESSION_COOKIE_NAME = "admin_session"
SESSION_TTL_SECONDS = 12 * 60 * 60

# OWASP's 2023 floor; slow on purpose.
PBKDF2_ITERATIONS = 600_000
PBKDF2_KEY_LENGTH = 32


@dataclass
class DemoAccount:
    email: str
    username: str
    # Derived at import only because a runnable demo has to document its credentials.
    salt: bytes
    hash: bytes
    display_name: str
    is_superuser: bool
    locale: str


DEMO_CREDENTIALS = [
    ("admin@example.com", "admin", "polyadmin", "Demo Admin", True, ""),
    ("viewer@example.com", "viewer", "polyadmin", "Demo Viewer", False, ""),
    ("amelie@example.com", "amelie", "polyadmin", "Amélie", True, "fr"),
]


def _derive(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS, PBKDF2_KEY_LENGTH)


def _session_secret() -> bytes:
    # The random fallback means sessions don't survive a restart or span replicas: fine only for a demo.
    from_env = os.environ.get("ADMIN_SESSION_SECRET")
    if from_env:
        return from_env.encode()
    logger.warning(
        "ADMIN_SESSION_SECRET is unset -- using a random per-process secret, "
        "so sessions end when this process does"
    )
    return secrets.token_bytes(32)


class ReadOnlyForNonSuperusers:
    # Not SuperuserAuthorizer: all-or-nothing, it would deny a non-superuser even dashboard.view.
    def can(self, principal: Any, permission: str, resource: Any = None) -> bool:
        if principal is None:
            return False
        if principal.is_superuser:
            return True
        if permission == DASHBOARD_VIEW:
            return True
        return permission.endswith((".view", ".list", ".export"))


class CookieSessionBackend:
    def __init__(self) -> None:
        self._secret = _session_secret()
        self._accounts: dict[str, DemoAccount] = {}
        for email, username, password, display_name, is_superuser, locale in DEMO_CREDENTIALS:
            salt = secrets.token_bytes(16)
            account = DemoAccount(
                email=email,
                username=username,
                salt=salt,
                hash=_derive(password, salt),
                display_name=display_name,
                is_superuser=is_superuser,
                locale=locale,
            )
            # Indexed under both so the "username or email" field resolves either.
            self._accounts[email] = account
            self._accounts[username] = account

    def verify_credentials(self, request: Any, identifier: str, password: str) -> Principal | None:
        account = self._accounts.get(identifier.strip().lower())
        if account is None:
            # Hash anyway so an unknown account is not measurably faster than a wrong password.
            _derive(password, b"\x00" * 16)
            return None
        if not hmac.compare_digest(_derive(password, account.salt), account.hash):
            return None
        return self._principal(account)

    def begin_session(self, request: Any, principal: Any, response: Any) -> None:
        response.set_cookie(
            SESSION_COOKIE_NAME,
            self._sign(str(principal.id), int(time.time()) + SESSION_TTL_SECONDS),
            max_age=SESSION_TTL_SECONDS,
            path="/",
            httponly=True,
            samesite="lax",
            # Secure only over TLS so the example works on a LAN address.
            secure=request.url.scheme == "https",
        )

    def end_session(self, request: Any, response: Any) -> None:
        response.delete_cookie(SESSION_COOKIE_NAME, path="/")

    def authenticate(self, request: Any) -> Principal | None:
        # Implements both interfaces because it must parse exactly what begin_session wrote.
        subject = self._verify(request.cookies.get(SESSION_COOKIE_NAME, ""))
        if subject is None:
            return None
        account = self._accounts.get(subject)
        if account is None:
            # A valid signature over a deleted account is still not authenticated.
            return None
        return self._principal(account)

    def _principal(self, account: DemoAccount) -> Principal:
        return Principal(
            id=account.email,
            display_name=account.display_name,
            is_superuser=account.is_superuser,
            extra={"locale": account.locale},
        )

    def _sign(self, subject: str, expires_at: int) -> str:
        # The MAC covers subject and expiry so neither can be edited alone.
        payload = f"{subject}|{expires_at}"
        return f"{payload}|{self._mac(payload)}"

    def _verify(self, cookie: str) -> str | None:
        if not cookie:
            return None
        # Exactly three fields: a "|" in the subject would shift the expiry and MAC along.
        parts = cookie.split("|")
        if len(parts) != 3:
            return None
        subject, expiry, mac = parts
        if not hmac.compare_digest(self._mac(f"{subject}|{expiry}"), mac):
            return None
        # Checked only after the signature: an unsigned expiry is attacker-controlled.
        try:
            if time.time() > int(expiry):
                return None
        except ValueError:
            return None
        return subject

    def _mac(self, payload: str) -> str:
        return hmac.new(self._secret, payload.encode(), hashlib.sha256).hexdigest()
