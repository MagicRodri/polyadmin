from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from polyadmin.i18n import N_


@dataclass
class Principal:
    id: Any
    display_name: str = ""
    is_superuser: bool = False
    extra: dict[str, Any] = field(default_factory=dict)


class Authenticator(Protocol):
    def authenticate(self, request: Any) -> Principal | None:
        # May be async; the FastAPI adapter awaits it.
        ...


class AllowAllAuthenticator:
    def __init__(self, principal: Principal | None = None) -> None:
        # Only this default name is translated, never a principal's own.
        self._principal = principal or Principal(id="anonymous", display_name=N_("Anonymous"), is_superuser=True)

    def authenticate(self, request: Any) -> Principal | None:
        return self._principal


class DenyAllAuthenticator:
    def authenticate(self, request: Any) -> Principal | None:
        return None
