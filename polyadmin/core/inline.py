from __future__ import annotations

from typing import TYPE_CHECKING, Any

from polyadmin.core._async import maybe_await
from polyadmin.core.query import ListRequest, alist_objects

if TYPE_CHECKING:
    from polyadmin.core.model_admin import ModelAdmin

STACKED = "stacked"
TABULAR = "tabular"


class Inline:
    def __init__(
        self,
        child: str,
        fk_field: str,
        *,
        layout: str = STACKED,
        label: str | None = None,
    ) -> None:
        self.child = child
        self.fk_field = fk_field
        self.layout = layout
        self.label = label


class StackedInline(Inline):
    def __init__(self, child: str, fk_field: str, *, label: str | None = None) -> None:
        super().__init__(child, fk_field, layout=STACKED, label=label)


class TabularInline(Inline):
    def __init__(self, child: str, fk_field: str, *, label: str | None = None) -> None:
        super().__init__(child, fk_field, layout=TABULAR, label=label)


async def afilter_inline_children(
    child_admin: ModelAdmin, fk_field: str, parent_admin: ModelAdmin, parent_pk: Any
) -> list[Any]:
    if hasattr(child_admin, "list_page"):
        objects, _ = await alist_objects(
            child_admin, ListRequest(filters={fk_field: str(parent_pk)}, unlimited=True)
        )
        return list(objects)
    field = child_admin.get_field(fk_field)
    parent_pk_str = str(parent_pk)
    result = []
    for obj in await maybe_await(child_admin.get_queryset()):
        related = field.get_value(obj)
        if related is None:
            continue
        if str(parent_admin.get_pk(related)) == parent_pk_str:
            result.append(obj)
    return result


# Keeps a tabular row close to the height of its single-line neighbours.
INLINE_MULTISELECT_ROWS = 4
