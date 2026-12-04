from __future__ import annotations

from typing import Any

from polyadmin.core.admin import Admin
from polyadmin.core.authorization import resource_permission
from polyadmin.core.model_admin import ModelAdmin


def compute_permissions(
    admin: Admin, principal: Any, model_admin: ModelAdmin, obj: Any = None
) -> dict[str, bool]:
    # UX only: the routes enforce permissions independently.
    slug = model_admin.get_slug()

    def allowed(capability: bool, action: str) -> bool:
        if not capability:
            return False
        if admin.authorizer is None:
            return True
        resource = model_admin if obj is None else obj
        return admin.authorizer.can(principal, resource_permission(slug, action), resource)

    # can_* keys: "update" would collide with dict.update under Jinja's dot notation.
    return {
        "can_view": allowed(model_admin.can_view, "view"),
        "can_create": allowed(model_admin.can_create, "create"),
        "can_update": allowed(model_admin.can_update, "update"),
        "can_delete": allowed(model_admin.can_delete, "delete"),
        "can_export": allowed(model_admin.can_export, "export"),
    }
