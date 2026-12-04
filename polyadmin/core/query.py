from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Protocol
from urllib.parse import quote

from polyadmin.core._async import maybe_await
from polyadmin.core.filter import RelationFilter
from polyadmin.core.relation import MANY

DEFAULT_PAGE_SIZE = 25

DEFAULT_EMPTY_VALUE = "\u2014"


@dataclass
class ListRequest:
    search: str | None = None
    filters: dict[str, str] = field(default_factory=dict)
    ordering: str | None = None
    page: int = 1
    page_size: int = 0
    # Separate from page_size 0 so "unset" and "all" stay distinguishable.
    unlimited: bool = False

    def window(self) -> tuple[int, int]:
        if self.unlimited:
            return 0, 0
        size = self.page_size if self.page_size and self.page_size >= 1 else DEFAULT_PAGE_SIZE
        page = self.page if self.page and self.page >= 1 else 1
        return (page - 1) * size, size


class ListQuerier(Protocol):
    # All-or-nothing: re-applying in memory would double-filter.
    def list_page(self, list_request: ListRequest) -> tuple[list[Any], int]:
        ...


def apply_search(model_admin: Any, objects: list[Any], search: str | None) -> list[Any]:
    if not search:
        return objects
    term = search.lower()
    fields = [model_admin.get_field(name) for name in model_admin.search_fields]
    if not fields:
        return objects

    def matches(obj: Any) -> bool:
        return any(term in str(f.get_value(obj)).lower() for f in fields if f.get_value(obj) is not None)

    return [obj for obj in objects if matches(obj)]


def apply_filters(model_admin: Any, objects: list[Any], raw_filters: dict[str, str]) -> list[Any]:
    for filt in model_admin.filters:
        if filt.name in raw_filters:
            objects = filt.apply(objects, raw_filters[filt.name], model_admin)
    return objects


def is_sortable(model_admin: Any, name: str) -> bool:
    sortable = model_admin.sortable_by
    return True if sortable is None else name in sortable


def links_to_record(model_admin: Any, name: str) -> bool:
    linked = model_admin.list_display_links
    if linked is None:
        display = list(model_admin.list_display)
        return bool(display) and display[0] == name
    return name in linked


def apply_ordering(model_admin: Any, objects: list[Any], ordering: str | None) -> list[Any]:
    if not ordering:
        return objects
    reverse = ordering.startswith("-")
    name = ordering[1:] if reverse else ordering
    try:
        target_field = model_admin.get_field(name)
    except KeyError:
        return objects

    def sort_key(obj: Any) -> tuple[bool, Any]:
        value = target_field.get_value(obj)
        # None values sort last regardless of direction.
        return (value is None, value)

    return sorted(objects, key=sort_key, reverse=reverse)


def execute_list_query(model_admin: Any, objects: list[Any], list_request: ListRequest) -> list[Any]:
    objects = apply_search(model_admin, objects, list_request.search)
    objects = apply_filters(model_admin, objects, list_request.filters)
    objects = apply_ordering(model_admin, objects, list_request.ordering)
    return objects


def apply_defaults(model_admin: Any, list_request: ListRequest) -> ListRequest:
    # Resolved before the query so a list_page implementation sees them too.
    changes = {}
    # Restricts hand-typed URLs too; the default ordering is exempt as the admin's own choice.
    if list_request.ordering and not is_sortable(model_admin, list_request.ordering.lstrip("-")):
        list_request = replace(list_request, ordering=None)
    if not list_request.ordering:
        changes["ordering"] = model_admin.get_default_ordering()
    # An unlimited request deliberately has no page.
    if not list_request.unlimited and list_request.page_size < 1:
        changes["page_size"] = model_admin.get_page_size()
    return replace(list_request, **changes) if changes else list_request


def list_objects(model_admin: Any, list_request: ListRequest) -> tuple[list[Any], int]:
    # The single path every consumer goes through, so they cannot drift.
    list_request = apply_defaults(model_admin, list_request)
    if hasattr(model_admin, "list_page"):
        return model_admin.list_page(list_request)
    objects = execute_list_query(model_admin, model_admin.get_queryset(), list_request)
    total = len(objects)
    offset, limit = list_request.window()
    offset = min(offset, total)
    end = total if limit == 0 else min(offset + limit, total)
    return objects[offset:end], total


async def alist_objects(model_admin: Any, list_request: ListRequest) -> tuple[list[Any], int]:
    list_request = apply_defaults(model_admin, list_request)
    if hasattr(model_admin, "list_page"):
        return await maybe_await(model_admin.list_page(list_request))
    objects = execute_list_query(model_admin, await maybe_await(model_admin.get_queryset()), list_request)
    total = len(objects)
    offset, limit = list_request.window()
    offset = min(offset, total)
    end = total if limit == 0 else min(offset + limit, total)
    return objects[offset:end], total


async def afilter_values(model_admin: Any, filt: Any) -> list[Any]:
    if hasattr(model_admin, "filter_values"):
        return list(await maybe_await(model_admin.filter_values(filt.name)))
    objects, _ = await alist_objects(model_admin, ListRequest(unlimited=True))
    try:
        field = model_admin.get_field(filt.name)
    except KeyError:
        return []
    relation = getattr(field, "relation", None)
    if relation is None:
        return [field.get_value(obj) for obj in objects]
    resolve_pk = filt._pk if isinstance(filt, RelationFilter) else RelationFilter(filt.name)._pk
    values = []
    for obj in objects:
        related = relation.get_value(obj)
        if related is None:
            continue
        many = relation.cardinality == MANY or isinstance(related, list | tuple | set)
        for member in related if many else [related]:
            values.append(resolve_pk(member))
    return values


LIST_TOKEN_FIELD = "_list"


def safe_list_token(token: str | None, host: str, base_path: str) -> str:
    from polyadmin.core.csrf import safe_redirect_path

    if not token:
        return ""
    return safe_redirect_path(token, host, base_path, "") or ""


def with_list_token(url: str, token: str) -> str:
    if not token:
        return url
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}{LIST_TOKEN_FIELD}={quote(token, safe='')}"


# A form cannot concatenate two inputs, so a range posts three fields.
RANGE_FOR_FIELD = "_range_for"
RANGE_FROM_FIELD = "_range_from"
RANGE_TO_FIELD = "_range_to"


def fold_range_params(
    model_admin: Any, filters: dict[str, str], range_for: str, from_value: str, to_value: str
) -> None:
    # range_for comes from the client, so it is honoured only for a declared filter.
    if not range_for:
        return
    if not any(filt.name == range_for for filt in model_admin.filters):
        return
    if not from_value and not to_value:
        filters.pop(range_for, None)
        return
    filters[range_for] = f"{from_value}:{to_value}"
