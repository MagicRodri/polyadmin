from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from polyadmin.core._async import maybe_await
from polyadmin.core.admin import Admin
from polyadmin.core.authorization import resource_permission
from polyadmin.core.field import Field
from polyadmin.core.filter import (
    FILTER_KIND_RELATION,
    FILTER_KIND_VALUES,
    RelatedOnlyFilter,
    distinct_choice_values,
)
from polyadmin.core.model_admin import ModelAdmin
from polyadmin.core.query import ListRequest, afilter_values, alist_objects
from polyadmin.core.relation import Relation


def _relation_fields(
    model_admin: ModelAdmin, names: list[str]
) -> Iterator[tuple[str, Field, Relation]]:
    for name in names:
        field = model_admin.get_field(name)
        relation = getattr(field, "relation", None)
        if relation is not None:
            yield name, field, relation


def compute_relation_permissions(
    admin: Admin, principal: Any, model_admin: ModelAdmin, names: list[str]
) -> dict[str, bool]:
    # The admin must not link to an object the principal may not see.
    result: dict[str, bool] = {}
    for _, _, relation in _relation_fields(model_admin, names):
        if relation.target in result:
            continue
        try:
            target_admin = admin.get_model_admin(relation.target)
        except KeyError:
            result[relation.target] = False
            continue
        if not target_admin.can_view:
            result[relation.target] = False
        elif admin.authorizer is None:
            result[relation.target] = True
        else:
            result[relation.target] = admin.authorizer.can(
                principal, resource_permission(relation.target, "view"), target_admin
            )
    return result


async def compute_relation_options(
    admin: Admin, model_admin: ModelAdmin, obj: Any = None
) -> dict[str, dict[str, Any]]:
    autocomplete_names = set(model_admin.autocomplete_fields)
    result: dict[str, dict[str, Any]] = {}
    for name, field, relation in _relation_fields(
        model_admin, model_admin.get_form_fields()
    ):
        try:
            target_admin = admin.get_model_admin(relation.target)
        except KeyError:
            continue
        if not target_admin.can_view:
            continue
        display_field = target_admin.get_field(relation.display_field)
        current = field.get_value(obj) if obj is not None else None

        if name in autocomplete_names and field.field_type in (
            "foreignkey",
            "onetoone",
        ):
            selected_pk = target_admin.get_pk(current) if current is not None else None
            selected_label = (
                display_field.get_value(current) if current is not None else None
            )
            result[name] = {
                "options": [],
                "selected_pk": selected_pk,
                "selected_pks": [],
                "autocomplete": True,
                "selected_label": selected_label,
                "lookup_target": relation.target,
            }
            continue

        # unlimited: a non-autocomplete relation renders every choice inline.
        related_objects, _ = await alist_objects(target_admin, ListRequest(unlimited=True))
        options = [
            (target_admin.get_pk(related), display_field.get_value(related))
            for related in related_objects
        ]
        if field.field_type == "manytomany":
            selected_pks = [target_admin.get_pk(related) for related in (current or [])]
            result[name] = {
                "options": options,
                "selected_pk": None,
                "selected_pks": selected_pks,
                "autocomplete": False,
            }
        else:
            selected_pk = target_admin.get_pk(current) if current is not None else None
            result[name] = {
                "options": options,
                "selected_pk": selected_pk,
                "selected_pks": [],
                "autocomplete": False,
            }
    return result


async def relation_filter_choices(
    admin: Admin, principal: Any, model_admin: ModelAdmin, field: Any
) -> list[dict[str, str]] | None:
    # None means the caller drops the filter: an empty filter group reads as a broken control.
    relation = getattr(field, "relation", None)
    if relation is None:
        return None
    allowed = compute_relation_permissions(admin, principal, model_admin, [field.name])
    if not allowed.get(relation.target, False):
        return None
    target_admin = admin.get_model_admin(relation.target)
    if target_admin is None:
        return None
    related_objects, _ = await alist_objects(target_admin, ListRequest(unlimited=True))
    try:
        display_field = target_admin.get_field(relation.display_field)
    except KeyError:
        display_field = None
    choices = []
    for related in related_objects:
        pk = str(target_admin.get_pk(related))
        label = str(display_field.get_value(related)) if display_field is not None else pk
        choices.append({"value": pk, "label": label})
    return choices


async def sourced_filter_choices_for(
    admin: Admin,
    principal: Any,
    model_admin: ModelAdmin,
    filters: dict[str, str] | None = None,
    base_path: str = "/admin",
) -> dict[str, dict[str, Any] | None]:
    filters = filters or {}
    sourced: dict[str, dict[str, Any] | None] = {}
    for filt in model_admin.filters:
        if filt.control_kind == FILTER_KIND_VALUES:
            values = distinct_choice_values(await afilter_values(model_admin, filt))
            sourced[filt.name] = {
                "choices": [{"value": value, "label": value} for value in values],
                "combobox": None,
            }
            continue
        if filt.control_kind != FILTER_KIND_RELATION:
            continue
        try:
            field = model_admin.get_field(filt.name)
        except KeyError:
            sourced[filt.name] = None
            continue
        if isinstance(filt, RelatedOnlyFilter):
            choices = await relation_filter_choices(admin, principal, model_admin, field)
            if choices is not None:
                referenced = {str(value) for value in await afilter_values(model_admin, filt)}
                choices = [choice for choice in choices if choice["value"] in referenced]
            sourced[filt.name] = None if choices is None else {"choices": choices, "combobox": None}
            continue
        if filt.name in model_admin.autocomplete_fields:
            if not relation_filter_target_is_viewable(admin, principal, model_admin, field):
                sourced[filt.name] = None
                continue
            sourced[filt.name] = {
                "choices": [],
                "combobox": await relation_filter_combobox(
                    admin, principal, model_admin, field, filters.get(filt.name, ""), base_path
                ),
            }
            continue
        choices = await relation_filter_choices(admin, principal, model_admin, field)
        sourced[filt.name] = None if choices is None else {"choices": choices, "combobox": None}
    return sourced


def relation_filter_target_is_viewable(
    admin: Admin, principal: Any, model_admin: ModelAdmin, field: Any
) -> bool:
    relation = getattr(field, "relation", None)
    if relation is None:
        return False
    allowed = compute_relation_permissions(admin, principal, model_admin, [field.name])
    return allowed.get(relation.target, False)


async def relation_filter_combobox(
    admin: Admin, principal: Any, model_admin: ModelAdmin, field: Any, current: str, base_path: str
) -> dict[str, str]:
    relation = field.relation
    result = {
        "lookup_url": f"{base_path}/{relation.target}/lookup",
        "selected_pk": "",
        "selected_label": "",
    }
    if not current:
        return result
    target_admin = admin.get_model_admin(relation.target)
    if target_admin is None:
        return result
    # The trigger must show what is selected.
    related = await maybe_await(target_admin.get_object(current))
    if related is None:
        return result
    result["selected_pk"] = current
    try:
        display_field = target_admin.get_field(relation.display_field)
        result["selected_label"] = str(display_field.get_value(related))
    except KeyError:
        result["selected_label"] = current
    return result
