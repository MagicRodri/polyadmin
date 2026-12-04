from __future__ import annotations

import hashlib
from collections.abc import Awaitable, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from polyadmin.core._async import maybe_await
from polyadmin.core.authorization import resource_permission

DELETE_PREVIEW_SAMPLE = 10


@dataclass(frozen=True)
class DeleteGroup:
    resource: str = ""
    label: str = ""
    objects: Sequence[Any] = ()
    total: int = 0


@dataclass(frozen=True)
class DeletePreview:
    cascades: Sequence[DeleteGroup] = ()
    protected: Sequence[DeleteGroup] = ()


class DeletePreviewer(Protocol):
    def delete_preview(self, objects: list[Any]) -> DeletePreview | Awaitable[DeletePreview]: ...


@dataclass
class ResolvedDeleteGroup:
    label: str
    total: int
    model_admin: Any = None
    visible: list[Any] = field(default_factory=list)
    texts: list[str] = field(default_factory=list)
    hidden: int = 0
    more: int = 0


@dataclass
class ResolvedDeletePreview:
    cascades: list[ResolvedDeleteGroup] = field(default_factory=list)
    protected: list[ResolvedDeleteGroup] = field(default_factory=list)
    denied_types: list[str] = field(default_factory=list)
    blocked: bool = False


def previews_deletes(model_admin: Any) -> bool:
    return callable(getattr(model_admin, "delete_preview", None))


async def resolve_delete_preview(admin: Any, model_admin: Any, principal: Any, objects: Sequence[Any]) -> ResolvedDeletePreview:
    if not previews_deletes(model_admin):
        return ResolvedDeletePreview()
    preview = await maybe_await(model_admin.delete_preview(list(objects)))
    out = ResolvedDeletePreview()
    for group in preview.cascades:
        resolved = _resolve_group(admin, principal, group)
        if resolved is None:
            continue
        out.cascades.append(resolved)
        target = resolved.model_admin
        if target is not None and not _allows(
            admin, principal, target.can_delete, resource_permission(target.get_slug(), "delete"), target
        ):
            out.denied_types.append(resolved.label)
    for group in preview.protected:
        resolved = _resolve_group(admin, principal, group)
        if resolved is not None:
            out.protected.append(resolved)
    out.blocked = bool(out.protected or out.denied_types)
    return out


def _resolve_group(admin: Any, principal: Any, group: DeleteGroup) -> ResolvedDeleteGroup | None:
    total = max(group.total, len(group.objects))
    if total == 0:
        return None
    sample = list(group.objects)[:DELETE_PREVIEW_SAMPLE]
    resolved = ResolvedDeleteGroup(label=group.label, total=total, more=total - len(sample))
    if not group.resource:
        if not group.label:
            raise ValueError("A DeleteGroup needs a resource or a label.")
        resolved.texts = [str(obj) for obj in sample]
        return resolved
    try:
        target = admin.get_model_admin(group.resource)
    except KeyError:
        raise ValueError(f"delete_preview names unregistered resource {group.resource!r}.") from None
    resolved.model_admin = target
    resolved.label = resolved.label or target.get_verbose_name()
    # Counted, never named: the user learns something exists, not what.
    permission = resource_permission(target.get_slug(), "view")
    viewable = _allows(admin, principal, target.can_view, permission, target)
    for obj in sample:
        if viewable and _allows(admin, principal, True, permission, obj):
            resolved.visible.append(obj)
        else:
            resolved.hidden += 1
    return resolved


def _allows(admin: Any, principal: Any, capability: bool, permission: str, resource: Any) -> bool:
    if not capability:
        return False
    return admin.authorizer is None or admin.authorizer.can(principal, permission, resource)


def selection_fingerprint(model_admin: Any, objects: Sequence[Any]) -> str:
    pks = sorted(str(model_admin.get_pk(obj)) for obj in objects)
    return hashlib.sha256("\n".join(pks).encode()).hexdigest()
