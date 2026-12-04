from __future__ import annotations

from typing import Any, Protocol

DASHBOARD_VIEW = "dashboard.view"


def resource_permission(slug: str, action: str) -> str:
    return f"{slug}.{action}"


class Authorizer(Protocol):
    def can(self, principal: Any, permission: str, resource: Any = None) -> bool: ...


class AllowAllAuthorizer:
    def can(self, principal: Any, permission: str, resource: Any = None) -> bool:
        return True


class DenyAllAuthorizer:
    def can(self, principal: Any, permission: str, resource: Any = None) -> bool:
        return False


class SuperuserAuthorizer:
    def can(self, principal: Any, permission: str, resource: Any = None) -> bool:
        return bool(getattr(principal, "is_superuser", False))
