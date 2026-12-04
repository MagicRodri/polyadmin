from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any
from urllib.parse import quote, urlencode

from polyadmin.core.action import BULK_EDIT_NAME, DELETE_SELECTED_NAME
from polyadmin.core.widget import WidgetUnavailable
from polyadmin.core.admin import Admin
from polyadmin.core.delete import (
    DELETE_PREVIEW_SAMPLE,
    ResolvedDeletePreview,
    previews_deletes,
)
from polyadmin.core.filter import (
    FILTER_KIND_DATE_RANGE,
    FILTER_KIND_NUMBER_RANGE,
    FILTER_KIND_RELATION,
    FILTER_KIND_VALUES,
    date_filter_range_values,
    numeric_filter_range_values,
)
from polyadmin.core.model_admin import ModelAdmin
from polyadmin.core.pagination import Page
from polyadmin.core.query import (
    LIST_TOKEN_FIELD,
    RANGE_FOR_FIELD,
    RANGE_FROM_FIELD,
    RANGE_TO_FIELD,
    ListRequest,
    is_sortable,
    links_to_record,
    with_list_token,
)
from polyadmin.i18n import gettext, ngettext


def default_permissions(model_admin: ModelAdmin) -> dict[str, bool]:
    # can_* keys: "update" would collide with dict.update under Jinja's dot notation.
    return {
        "can_view": model_admin.can_view,
        "can_create": model_admin.can_create,
        "can_update": model_admin.can_update,
        "can_delete": model_admin.can_delete,
        "can_export": model_admin.can_export,
    }


def _object_label(model_admin: ModelAdmin, obj: Any) -> str:
    display_fields = (
        list(model_admin.search_fields)
        or list(model_admin.list_display)
        or model_admin.get_detail_fields()
    )
    if display_fields:
        field = model_admin.get_field(display_fields[0])
        return str(field.get_value(obj))
    return str(model_admin.get_pk(obj))


PAGE_SIZE_CHOICES = (10, 25, 50, 100)
DEFAULT_PAGE_SIZE = 25

_KEEP = object()


def _list_url(
    model_admin: ModelAdmin,
    list_request: ListRequest,
    base_path: str,
    *,
    search: Any = _KEEP,
    filters: Any = _KEEP,
    ordering: Any = _KEEP,
    page: int | None = None,
    page_size: Any = _KEEP,
) -> str:
    search = list_request.search if search is _KEEP else search
    filters = list_request.filters if filters is _KEEP else filters
    ordering = list_request.ordering if ordering is _KEEP else ordering
    page_size = list_request.page_size if page_size is _KEEP else page_size

    params: list[tuple[str, str]] = []
    if search:
        params.append(("search", search))
    for name, value in (filters or {}).items():
        params.append((f"filter[{name}]", value))
    if ordering:
        params.append(("sort", ordering))
    # Page 1 and the default size are implied, so "reset" is a bare path.
    if page and page > 1:
        params.append(("page", str(page)))
    if page_size and page_size != DEFAULT_PAGE_SIZE:
        params.append(("page_size", str(page_size)))
    query = f"?{urlencode(params)}" if params else ""
    return f"{base_path}/{model_admin.get_slug()}{query}"


def _filter_form_hidden(
    list_request: ListRequest, exclude: str
) -> list[dict[str, str]]:
    hidden = []
    if list_request.search:
        hidden.append({"name": "search", "value": list_request.search})
    if list_request.ordering:
        hidden.append({"name": "sort", "value": list_request.ordering})
    # Page is dropped: narrowing a list returns to page 1.
    for name in sorted(n for n in list_request.filters if n != exclude):
        hidden.append({"name": f"filter[{name}]", "value": list_request.filters[name]})
    return hidden


def _filter_controls(
    model_admin: ModelAdmin,
    list_request: ListRequest,
    base_path: str,
    relation_choices: dict[str, dict[str, Any] | None] | None = None,
) -> list[dict[str, Any]]:
    relation_choices = relation_choices or {}
    controls = []
    for filt in model_admin.filters:
        current = list_request.filters.get(filt.name, "")
        others = {n: v for n, v in list_request.filters.items() if n != filt.name}

        sourced: list[dict[str, str]] = []
        combobox = None
        if filt.control_kind in (FILTER_KIND_RELATION, FILTER_KIND_VALUES):
            from_target = relation_choices.get(filt.name)
            if from_target is None:
                continue
            sourced = from_target["choices"]
            combobox = from_target["combobox"]

        pairs = [
            *filt.choices_with_labels(),
            *((choice["value"], choice["label"]) for choice in sourced),
        ]
        # Dropping the parameter would bring the default back, so "All" is spelled out.
        defaulted = filt.name in getattr(model_admin, "default_filters", {})
        chosen = filt.name in list_request.filters
        choices = []
        for value, label in pairs:
            combined = {**others, filt.name: value} if value or defaulted else others
            choices.append(
                {
                    "value": value,
                    "label": label,
                    "selected": value == current and (chosen or not defaulted or bool(value)),
                    "url": _list_url(
                        model_admin, list_request, base_path, filters=combined
                    ),
                }
            )
        range_from, range_to = "", ""
        if filt.control_kind == FILTER_KIND_DATE_RANGE:
            values = date_filter_range_values(current)
            if values is not None:
                range_from, range_to = values
        elif filt.control_kind == FILTER_KIND_NUMBER_RANGE:
            values = numeric_filter_range_values(current)
            if values is not None:
                range_from, range_to = values
        controls.append(
            {
                "name": filt.name,
                "label": filt.label,
                "choices": choices,
                "active": next(
                    (c["label"] for c in choices if c["selected"] and c["value"]), None
                ),
                "clear_url": _list_url(
                    model_admin, list_request, base_path, filters=others
                ),
                # Counted on the raw value: a custom range or combobox selection matches no declared choice.
                "current": current,
                "kind": filt.control_kind,
                "range_from": range_from,
                "range_to": range_to,
                # Every other parameter rides as a hidden field, so submitting changes only this filter.
                "form_action": f"{base_path}/{model_admin.get_slug()}",
                "hidden": _filter_form_hidden(list_request, filt.name),
                "uses_combobox": combobox is not None,
                "lookup_url": (combobox or {}).get("lookup_url", ""),
                "selected_pk": (combobox or {}).get("selected_pk", ""),
                "selected_label": (combobox or {}).get("selected_label", ""),
            }
        )
    return controls


def _filter_choice_url(
    model_admin: ModelAdmin,
    list_request: ListRequest,
    base_path: str,
    name: str,
    value: str,
) -> str:
    filters = {other: v for other, v in list_request.filters.items() if other != name}
    if value:
        filters[name] = value
    return _list_url(model_admin, list_request, base_path, filters=filters)


def _sort_controls(
    model_admin: ModelAdmin, list_request: ListRequest, base_path: str
) -> dict[str, Any]:
    ordering = list_request.ordering or ""
    controls = {}
    for name in model_admin.list_display:
        direction = (
            "asc" if ordering == name else ("desc" if ordering == f"-{name}" else None)
        )
        controls[name] = {
            "direction": direction,
            "sortable": is_sortable(model_admin, name),
            "asc_url": _list_url(model_admin, list_request, base_path, ordering=name),
            "desc_url": _list_url(
                model_admin, list_request, base_path, ordering=f"-{name}"
            ),
        }
    return controls


def _page_size_options(
    model_admin: ModelAdmin, list_request: ListRequest, base_path: str
) -> list[dict[str, Any]]:
    # Back to page 1: staying on page 7 at a larger size lands somewhere the reader never asked for.
    return [
        {
            "size": size,
            "selected": size == list_request.page_size,
            "url": _list_url(
                model_admin, list_request, base_path, page=None, page_size=size
            ),
        }
        for size in PAGE_SIZE_CHOICES
    ]


def _nav_link(
    key: str, label: str, url: str, icon: str, active_key: str | None
) -> dict[str, Any]:
    return {
        "type": "link",
        "key": key,
        "label": label,
        "url": url,
        "icon": icon,
        "active": key == active_key,
    }


# Fixed: a category is a string with no settings of its own.
GROUP_ICON = "folder"


def build_nav(
    admin: Admin, base_path: str, active_key: str | None
) -> list[dict[str, Any]]:
    order: list[dict[str, Any]] = []
    groups: dict[str, dict[str, Any]] = {}

    def add(link: dict[str, Any], category: str | None) -> None:
        if category is None:
            order.append(link)
            return
        group = groups.get(category)
        if group is None:
            group = {
                "type": "group",
                "label": category,
                "icon": GROUP_ICON,
                "links": [],
            }
            groups[category] = group
            order.append(group)
        group["links"].append(link)

    for ma in admin.model_admins:
        if ma.can_view:
            key = f"resource:{ma.get_slug()}"
            add(
                _nav_link(
                    key,
                    ma.get_verbose_name(),
                    f"{base_path}/{ma.get_slug()}",
                    ma.icon,
                    active_key,
                ),
                ma.category,
            )
    for page in admin.pages:
        if page.show_in_nav:
            key = f"page:{page.path}"
            add(
                _nav_link(
                    key, page.label, f"{base_path}{page.path}", page.icon, active_key
                ),
                page.category,
            )

    for entry in order:
        if entry["type"] == "group":
            entry["active"] = any(link["active"] for link in entry["links"])
    return order


def category_breadcrumb(category: str | None) -> list[dict[str, Any]]:
    if not category:
        return []
    return [{"label": gettext(category), "url": None, "active": False}]


def _list_crumb_url(model_admin: ModelAdmin, base_path: str, list_token: str) -> str:
    return list_token or f"{base_path}/{model_admin.get_slug()}"


def base_context(
    admin: Admin,
    *,
    model_admin: ModelAdmin | None = None,
    base_path: str = "/admin",
    messages: list[dict[str, Any]] | None = None,
    breadcrumbs: list[dict[str, Any]] | None = None,
    active_nav_key: str | None = None,
    principal: Any = None,
    csrf_token: str = "",
    list_token: str = "",
) -> dict[str, Any]:
    if active_nav_key is None and model_admin is not None:
        active_nav_key = f"resource:{model_admin.get_slug()}"
    return {
        "admin": admin,
        "list_token": list_token,
        "model_admin": model_admin,
        "base_path": base_path,
        "messages": messages or [],
        "site_title": admin.site_title,
        "site_logo_url": admin.site_logo_url,
        "favicon_url": (model_admin.favicon_url if model_admin and model_admin.favicon_url else "") or (admin.site_favicon_url or ""),
        "breadcrumbs": breadcrumbs or [],
        "nav_items": build_nav(admin, base_path, active_nav_key),
        "principal": principal,
        "csrf_token": csrf_token,
        "can_sign_out": admin.login_backend is not None,
    }


def list_context(
    admin: Admin,
    model_admin: ModelAdmin,
    page: Page,
    *,
    list_request: ListRequest | None = None,
    permissions: dict[str, bool] | None = None,
    relation_permissions: dict[str, bool] | None = None,
    base_path: str = "/admin",
    messages: list[dict[str, Any]] | None = None,
    principal: Any = None,
    csrf_token: str = "",
    relation_filter_choices: dict[str, dict[str, Any] | None] | None = None,
) -> dict[str, Any]:
    list_request = list_request or ListRequest()
    # page/page_size excluded: an export is of the whole filtered result.
    export_params: list[tuple[str, str]] = []
    if list_request.search:
        export_params.append(("search", list_request.search))
    for name, value in list_request.filters.items():
        export_params.append((f"filter[{name}]", value))
    if list_request.ordering:
        export_params.append(("sort", list_request.ordering))
    export_query = f"?{urlencode(export_params)}" if export_params else ""

    filter_controls = _filter_controls(
        model_admin, list_request, base_path, relation_filter_choices
    )

    breadcrumbs = [
        *category_breadcrumb(model_admin.category),
        {"label": gettext(model_admin.get_verbose_name()), "url": None, "active": True},
    ]

    return {
        **base_context(
            admin,
            principal=principal,
            csrf_token=csrf_token,
            model_admin=model_admin,
            base_path=base_path,
            messages=messages,
            breadcrumbs=breadcrumbs,
        ),
        "page": page,
        "actions": _action_infos(model_admin, model_admin.get_list_actions()),
        "previews_deletes": previews_deletes(model_admin),
        "linked_columns": [
            name
            for name in model_admin.list_display
            if links_to_record(model_admin, name)
        ],
        "list_query": (
            f"?{LIST_TOKEN_FIELD}={quote(_list_url(model_admin, list_request, base_path, page=list_request.page), safe='')}"
            if model_admin.preserve_filters
            else ""
        ),
        "list_display": list(model_admin.list_display),
        # "cells", not "values", which collides with dict.values under Jinja's dot notation.
        "rows": [
            {
                "pk": model_admin.get_pk(obj),
                "cells": model_admin.get_list_display_values(obj),
            }
            for obj in page.items
        ],
        "search": list_request.search or "",
        "filters": list_request.filters,
        "filter_controls": filter_controls,
        "range_for_field": RANGE_FOR_FIELD,
        "range_from_field": RANGE_FROM_FIELD,
        "range_to_field": RANGE_TO_FIELD,
        "sort_controls": _sort_controls(model_admin, list_request, base_path),
        "page_size_options": _page_size_options(model_admin, list_request, base_path),
        "page_urls": {
            "first": _list_url(model_admin, list_request, base_path, page=None),
            "previous": _list_url(
                model_admin, list_request, base_path, page=page.previous_page
            )
            if page.has_previous
            else None,
            "next": _list_url(model_admin, list_request, base_path, page=page.next_page)
            if page.has_next
            else None,
            "last": _list_url(
                model_admin, list_request, base_path, page=page.num_pages
            ),
        },
        # Sort and page size are how the table is read, not what narrows it.
        "reset_url": _list_url(
            model_admin, list_request, base_path, search=None, filters=None, page=None
        ),
        "has_active_filters": bool(list_request.search or list_request.filters),
        "active_filter_count": sum(
            1 for control in filter_controls if control["current"]
        ),
        "ordering": list_request.ordering or "",
        "export_query": export_query,
        "permissions": permissions or default_permissions(model_admin),
        "relation_permissions": relation_permissions or {},
        "reorderable": model_admin.enable_reordering,
    }


def detail_context(
    admin: Admin,
    model_admin: ModelAdmin,
    obj: Any,
    *,
    permissions: dict[str, bool] | None = None,
    relation_permissions: dict[str, bool] | None = None,
    base_path: str = "/admin",
    messages: list[dict[str, Any]] | None = None,
    principal: Any = None,
    csrf_token: str = "",
    list_token: str = "",
) -> dict[str, Any]:
    breadcrumbs = [
        *category_breadcrumb(model_admin.category),
        {
            "label": gettext(model_admin.get_verbose_name()),
            "url": _list_crumb_url(model_admin, base_path, list_token),
        },
        {"label": _object_label(model_admin, obj), "url": None, "active": True},
    ]
    return {
        **base_context(
            admin,
            principal=principal,
            csrf_token=csrf_token,
            model_admin=model_admin,
            base_path=base_path,
            messages=messages,
            breadcrumbs=breadcrumbs,
            list_token=list_token,
        ),
        "object": obj,
        "detail_fields": model_admin.get_detail_fields(),
        "actions": _action_infos(model_admin, model_admin.get_detail_actions()),
        "permissions": permissions or default_permissions(model_admin),
        "relation_permissions": relation_permissions or {},
    }


def form_context(
    admin: Admin,
    model_admin: ModelAdmin,
    *,
    obj: Any | None = None,
    data: dict[str, Any] | None = None,
    errors: dict[str, list[str]] | None = None,
    non_field_errors: list[str] | None = None,
    relation_options: dict[str, list[tuple[Any, Any]]] | None = None,
    permissions: dict[str, bool] | None = None,
    base_path: str = "/admin",
    messages: list[dict[str, Any]] | None = None,
    principal: Any = None,
    csrf_token: str = "",
    list_token: str = "",
) -> dict[str, Any]:
    slug = model_admin.get_slug()
    if obj is not None:
        form_action = f"{base_path}/{slug}/{model_admin.get_pk(obj)}/edit"
    else:
        form_action = f"{base_path}/{slug}/create"

    breadcrumbs = [
        *category_breadcrumb(model_admin.category),
        {
            "label": gettext(model_admin.get_verbose_name()),
            "url": _list_crumb_url(model_admin, base_path, list_token),
        },
    ]
    if obj is not None:
        breadcrumbs.append(
            {
                "label": _object_label(model_admin, obj),
                "url": with_list_token(
                    f"{base_path}/{slug}/{model_admin.get_pk(obj)}", list_token
                ),
            }
        )
        breadcrumbs.append({"label": gettext("Edit"), "url": None, "active": True})
    else:
        breadcrumbs.append({"label": gettext("New"), "url": None, "active": True})

    return {
        **base_context(
            admin,
            principal=principal,
            csrf_token=csrf_token,
            model_admin=model_admin,
            base_path=base_path,
            messages=messages,
            breadcrumbs=breadcrumbs,
            list_token=list_token,
        ),
        "object": obj,
        "data": data,
        "errors": errors or {},
        "non_field_errors": non_field_errors or [],
        "form_fields": model_admin.get_form_fields(),
        "fieldsets": model_admin.get_fieldsets(),
        "form_action": form_action,
        "allow_save_as": model_admin.save_as and obj is not None,
        # Empty on an edit form: rewriting an existing slug is how links rot.
        "prepopulated": (
            {
                target: {
                    "from": list(sources),
                    "unicode": target in model_admin.prepopulated_unicode,
                }
                for target, sources in model_admin.prepopulated_fields.items()
            }
            if obj is None
            else {}
        ),
        "relation_options": relation_options or {},
        # Delete is offered, so without the permission map the button renders for a principal the route rejects.
        "permissions": permissions or default_permissions(model_admin),
    }


def dashboard_context(
    admin: Admin,
    dashboard: Any,
    widgets: list[Any],
    *,
    cards: Sequence[dict[str, Any]] = (),
    filters_view: Sequence[dict[str, Any]] = (),
    exports: Sequence[Any] = (),
    base_path: str = "/admin",
    messages: list[dict[str, Any]] | None = None,
    principal: Any = None,
    csrf_token: str = "",
) -> dict[str, Any]:
    # base.html has no <h1>, so this crumb is the dashboard's only title.
    breadcrumbs = [
        {
            "label": gettext(getattr(dashboard, "title", None) or "Dashboard"),
            "url": None,
            "active": True,
        }
    ]
    return {
        **base_context(
            admin,
            principal=principal,
            csrf_token=csrf_token,
            model_admin=None,
            base_path=base_path,
            messages=messages,
            breadcrumbs=breadcrumbs,
        ),
        "dashboard": dashboard,
        "widgets": widgets,
        "cards": list(cards),
        "filters_view": list(filters_view),
        "exports": list(exports),
    }


def delete_selected_context(
    admin: Admin,
    model_admin: ModelAdmin,
    selection: dict[str, Any],
    preview: Any,
    *,
    base_path: str = "/admin",
    principal: Any = None,
    csrf_token: str = "",
) -> dict[str, Any]:
    slug = model_admin.get_slug()
    objects = selection["objects"]
    breadcrumbs = [
        *category_breadcrumb(model_admin.category),
        {
            "label": gettext(model_admin.get_verbose_name()),
            "url": f"{base_path}/{slug}",
        },
        {"label": gettext("Delete"), "url": None, "active": True},
    ]
    heading = ngettext(
        "Delete %(num)d record?", "Delete %(num)d records?", len(objects)
    ) % {"num": len(objects)}
    return {
        **base_context(
            admin,
            principal=principal,
            csrf_token=csrf_token,
            model_admin=model_admin,
            base_path=base_path,
            breadcrumbs=breadcrumbs,
        ),
        "heading": heading,
        "items": selection["items"],
        "more": max(len(objects) - DELETE_PREVIEW_SAMPLE, 0),
        "selection": selection,
        "preview": delete_preview_view(preview, base_path),
    }


def _action_infos(model_admin: ModelAdmin, actions: list[Any]) -> list[dict[str, Any]]:
    previews = previews_deletes(model_admin)
    infos = []
    for a in actions:
        preview = previews and a.name == DELETE_SELECTED_NAME
        infos.append(
            {
                "name": a.name,
                "label": a.label,
                "confirm": None if preview else a.confirm,
                "preview": preview,
            }
        )
    return infos


def action_form_context(
    admin: Admin,
    model_admin: ModelAdmin,
    action: Any,
    selection: dict[str, Any],
    *,
    fields: list[Any],
    data: dict[str, Any],
    errors: dict[str, list[str]],
    relation_options: dict[str, Any],
    ticked: set[str],
    blocked: list[str],
    base_path: str = "/admin",
    principal: Any = None,
    csrf_token: str = "",
) -> dict[str, Any]:
    slug = model_admin.get_slug()
    objects = selection["objects"]
    heading = gettext(action.label)
    breadcrumbs = [
        *category_breadcrumb(model_admin.category),
        {"label": gettext(model_admin.get_verbose_name()), "url": f"{base_path}/{slug}"},
        {"label": heading, "url": None, "active": True},
    ]
    return {
        **base_context(
            admin,
            principal=principal,
            csrf_token=csrf_token,
            model_admin=model_admin,
            base_path=base_path,
            breadcrumbs=breadcrumbs,
        ),
        "heading": heading,
        "action": action,
        "submit_label": gettext(action.submit_label or action.label),
        "count_text": ngettext("%(num)d record selected", "%(num)d records selected", len(objects))
        % {"num": len(objects)},
        "items": selection["items"],
        "more": max(len(objects) - DELETE_PREVIEW_SAMPLE, 0),
        "selection": selection,
        "fields": fields,
        "data": data,
        "errors": errors,
        "non_field_errors": errors.get("", []),
        "relation_options": relation_options,
        "bulk_edit": action.name == BULK_EDIT_NAME,
        "ticked": ticked,
        "blocked": blocked,
    }


def action_result_context(
    admin: Admin,
    model_admin: ModelAdmin,
    action: Any,
    page: Any,
    *,
    return_to: str,
    base_path: str = "/admin",
    principal: Any = None,
    csrf_token: str = "",
) -> dict[str, Any]:
    slug = model_admin.get_slug()
    heading = gettext(page.title)
    breadcrumbs = [
        *category_breadcrumb(model_admin.category),
        {"label": gettext(model_admin.get_verbose_name()), "url": f"{base_path}/{slug}"},
        {"label": gettext(action.label), "url": None, "active": True},
    ]
    return {
        **base_context(
            admin,
            principal=principal,
            csrf_token=csrf_token,
            model_admin=model_admin,
            base_path=base_path,
            breadcrumbs=breadcrumbs,
        ),
        "heading": heading,
        "message": gettext(page.message) if page.message else "",
        "items": [{"label": gettext(item.label), "value": item.value, "copyable": item.copy} for item in page.items],
        "return_to": return_to,
        "centered": page.align == "center",
    }


def delete_preview_view(
    preview: ResolvedDeletePreview | None, base_path: str
) -> dict[str, Any]:
    preview = preview or ResolvedDeletePreview()

    def group(g):
        items = [
            {
                "label": _object_label(g.model_admin, obj),
                "url": f"{base_path}/{g.model_admin.get_slug()}/{g.model_admin.get_pk(obj)}",
            }
            for obj in g.visible
        ]
        items += [{"label": text, "url": None} for text in g.texts]
        heading = gettext("%(label)s (%(num)d)") % {
            "label": gettext(g.label),
            "num": g.total,
        }
        return {"heading": heading, "items": items, "more": g.more, "hidden": g.hidden}

    return {
        "cascades": [group(g) for g in preview.cascades],
        "protected": [group(g) for g in preview.protected],
        "denied": ", ".join(gettext(label) for label in preview.denied_types),
        "blocked": preview.blocked,
    }


def delete_context(
    admin: Admin,
    model_admin: ModelAdmin,
    obj: Any,
    *,
    base_path: str = "/admin",
    messages: list[dict[str, Any]] | None = None,
    principal: Any = None,
    csrf_token: str = "",
    preview: ResolvedDeletePreview | None = None,
    list_token: str = "",
) -> dict[str, Any]:
    slug = model_admin.get_slug()
    breadcrumbs = [
        *category_breadcrumb(model_admin.category),
        {
            "label": gettext(model_admin.get_verbose_name()),
            "url": _list_crumb_url(model_admin, base_path, list_token),
        },
        {
            "label": _object_label(model_admin, obj),
            "url": with_list_token(
                f"{base_path}/{slug}/{model_admin.get_pk(obj)}", list_token
            ),
        },
        {"label": gettext("Delete"), "url": None, "active": True},
    ]
    return {
        **base_context(
            admin,
            principal=principal,
            csrf_token=csrf_token,
            model_admin=model_admin,
            base_path=base_path,
            messages=messages,
            breadcrumbs=breadcrumbs,
            list_token=list_token,
        ),
        "object": obj,
        "object_label": _object_label(model_admin, obj),
        "preview": delete_preview_view(preview, base_path),
    }


logger = logging.getLogger("polyadmin")

WIDGET_ICONS = {
    "admin/widgets/metric.html": "metric",
    "admin/widgets/progress.html": "progress",
    "admin/widgets/table.html": "table",
    "admin/widgets/chart.html": "chart",
    "admin/widgets/activity.html": "activity",
    "admin/widgets/donut.html": "donut",
    "admin/widgets/stat.html": "stat",
    "admin/widgets/timeline.html": "timeline",
    "admin/widgets/tabs.html": "tabs",
    "admin/widgets/metric_group.html": "metric",
    "admin/widgets/data_table.html": "table",
}


def _describe(widget: Any, dc: Any) -> str | None:
    # A failing description is logged and dropped rather than failing the page.
    try:
        return widget.describe(dc)
    except Exception:
        logger.exception("dashboard widget %r could not describe itself", widget.key)
        return None


def dashboard_card(widget: Any, *, dashboard: Any, dc: Any, base_path: str) -> dict[str, Any]:
    names = [f.name for f in dashboard.filters]
    lazy = widget.lazy
    trigger = ", ".join((["load"] if lazy else []) + [f"dashboard-filter-{n} from:body" for n in widget.reloads_on(names)])
    card = {
        "widget": widget,
        "icon": WIDGET_ICONS.get(widget.template, "metric"),
        "description": _describe(widget, dc),
        "lazy": lazy,
        "url": f"{base_path}/_widgets/{widget.key}",
        "trigger": trigger or None,
        "include": "#dashboard-filters" if dashboard.filters else None,
        "searchable": getattr(widget, "searchable", False),
        "search_placeholder": getattr(widget, "search_placeholder", None),
        "data": None,
        "state": None,
        "message": None,
    }
    if not lazy:
        try:
            card["data"] = widget.get_data()
        except WidgetUnavailable as exc:
            card["state"], card["message"] = "unavailable", exc.message
        except Exception:
            logger.exception("dashboard widget %r failed", widget.key)
            card["state"] = "unavailable"
    return card
