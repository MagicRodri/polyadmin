from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, ClassVar

from polyadmin.core._async import maybe_await
from polyadmin.core.action import BULK_EDIT_NAME, DELETE_SELECTED_NAME, Action, ActionError, action, collect_actions
from polyadmin.core.auth import Principal
from polyadmin.core.field import Field
from polyadmin.core.inline import Inline
from polyadmin.core.query import DEFAULT_EMPTY_VALUE
from polyadmin.i18n import N_, gettext, ngettext


@dataclass
class Fieldset:
    fields: Sequence[str] = ()
    title: str | None = None
    description: str = ""
    collapsed: bool = False

    def __post_init__(self) -> None:
        self.fields = list(self.fields)


class RecordFormError(Exception):
    def __init__(self, errors: dict[str, list[str]]) -> None:
        super().__init__(errors)
        self.errors = errors

    def text(self) -> str:
        return "; ".join(message for messages in self.errors.values() for message in messages)


def _error_text(exc: Exception) -> str:
    return exc.text() if isinstance(exc, RecordFormError) else str(exc)


class ModelAdmin:
    model: ClassVar[type]

    slug: ClassVar[str | None] = None
    category: ClassVar[str | None] = None
    icon: ClassVar[str] = "collection"
    favicon_url: ClassVar[str] = ""

    list_display: ClassVar[Sequence[str]] = ()
    form_fields: ClassVar[Sequence[str]] = ()
    fieldsets: ClassVar[Sequence[Fieldset]] = ()
    readonly_fields: ClassVar[Sequence[str]] = ()
    bulk_edit_fields: ClassVar[Sequence[str]] = ()
    ordering: ClassVar[str | None] = None
    list_per_page: ClassVar[int | None] = None
    empty_value_display: ClassVar[str | None] = None
    search_fields: ClassVar[Sequence[str]] = ()
    detail_fields: ClassVar[Sequence[str] | None] = None
    filters: ClassVar[Sequence[Any]] = ()
    fields: ClassVar[Sequence[Field]] = ()
    detail_actions: ClassVar[Sequence[str] | None] = None
    disable_delete_selected: ClassVar[bool] = False
    inlines: ClassVar[Sequence[Inline]] = ()
    autocomplete_fields: ClassVar[Sequence[str]] = ()

    sortable_by: ClassVar[Sequence[str] | None] = None
    list_display_links: ClassVar[Sequence[str] | None] = None
    # Create form only, so an existing record's slug is never rewritten.
    prepopulated_fields: ClassVar[dict[str, Sequence[str]]] = {}
    prepopulated_unicode: ClassVar[Sequence[str]] = ()
    save_as: ClassVar[bool] = False
    preserve_filters: ClassVar[bool] = True

    can_view: ClassVar[bool] = True
    can_create: ClassVar[bool] = True
    can_update: ClassVar[bool] = True
    can_delete: ClassVar[bool] = True
    can_export: ClassVar[bool] = True

    # Opt-in: the order is client-side only and never persisted.
    enable_reordering: ClassVar[bool] = False

    list_template: ClassVar[str | None] = None
    detail_template: ClassVar[str | None] = None
    form_template: ClassVar[str | None] = None
    delete_template: ClassVar[str | None] = None

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if "actions" in vars(cls):
            raise TypeError(
                f"{cls.__name__}.actions is no longer supported: declare each action as a "
                "method decorated with @action (polyadmin.core.action.action). "
                "See docs/model-admin.md#actions."
            )

    def __init__(self) -> None:
        if getattr(self, "model", None) is None:
            raise TypeError(f"{type(self).__name__} must define `model`.")
        self._fields: dict[str, Field] = self._build_fields()

    def get_slug(self) -> str:
        if self.slug:
            return self.slug
        return f"{self.model.__name__.lower()}s"

    def get_verbose_name(self) -> str:
        return self.model.__name__

    def _build_fields(self) -> dict[str, Field]:
        declared = {field.name: field for field in self.fields}
        implied_names = [
            *self.list_display,
            *self.get_form_fields(),
            *self.search_fields,
        ]
        for name in implied_names:
            if name not in declared:
                declared[name] = Field(name)
        return declared

    def get_fields(self) -> dict[str, Field]:
        return self._fields

    def get_field(self, name: str) -> Field:
        try:
            return self._fields[name]
        except KeyError:
            raise KeyError(
                f"{type(self).__name__} has no field {name!r}; "
                f"add it to `fields`, `list_display`, or `form_fields`."
            ) from None

    def get_list_display_values(self, obj: Any) -> dict[str, Any]:
        return {name: self.get_field(name).get_value(obj) for name in self.list_display}

    def get_pk(self, obj: Any) -> Any:
        return getattr(obj, "id", None)

    def get_form_fields(self) -> list[str]:
        if not self.fieldsets:
            return list(self.form_fields)
        names: list[str] = []
        for fieldset in self.fieldsets:
            names.extend(fieldset.fields)
        return names

    def get_readonly_fields(self, obj: Any = None) -> list[str]:
        return list(self.readonly_fields)

    def get_page_size(self) -> int:
        return self.list_per_page or 0

    def get_empty_value(self) -> str:
        return self.empty_value_display or DEFAULT_EMPTY_VALUE

    def get_default_ordering(self) -> str | None:
        return self.ordering

    def is_readonly(self, name: str, obj: Any = None) -> bool:
        return name in self.get_readonly_fields(obj)

    def get_fieldsets(self) -> list[Fieldset]:
        # Never empty: the form template renders groups unconditionally.
        if not self.fieldsets:
            return [Fieldset(fields=list(self.form_fields))]
        return list(self.fieldsets)

    def get_detail_fields(self) -> list[str]:
        if self.detail_fields is not None:
            return list(self.detail_fields)
        return list(dict.fromkeys([*self.list_display, *self.get_form_fields()]))

    def get_actions(self) -> list[Action]:
        # Bulk delete last, so the destructive action is never the first one offered.
        actions = collect_actions(self)
        builtins = (BULK_EDIT_NAME, DELETE_SELECTED_NAME)
        ordered = [a for a in actions if a.name not in builtins]
        if self.get_bulk_edit_fields() and self.can_update:
            ordered += [a for a in actions if a.name == BULK_EDIT_NAME]
        if not self.disable_delete_selected and self.can_delete:
            ordered += [a for a in actions if a.name == DELETE_SELECTED_NAME]
        return ordered

    def get_action(self, name: str) -> Action | None:
        for candidate in self.get_actions():
            if candidate.name == name:
                return candidate
        return None

    def get_list_actions(self) -> list[Action]:
        return [a for a in self.get_actions() if a.where in ("list", "both")]

    def get_detail_actions(self) -> list[Action]:
        candidates = [a for a in self.get_actions() if a.name not in (DELETE_SELECTED_NAME, BULK_EDIT_NAME)]
        if self.detail_actions is None:
            return [a for a in candidates if a.where in ("detail", "both")]
        by_name = {a.name: a for a in candidates}
        return [by_name[name] for name in self.detail_actions if name in by_name]

    def validate_detail_actions(self) -> None:
        known = {a.name for a in self.get_actions()}
        for name in self.detail_actions or ():
            if name not in known:
                raise ValueError(
                    f"{type(self).__name__}.detail_actions names {name!r}, which is not one of its actions {sorted(known)}."
                )

    def get_bulk_edit_fields(self) -> list[str]:
        return list(self.bulk_edit_fields)

    def get_bulk_edit_form(self) -> list[Field]:
        return [self.get_field(name) for name in self.get_bulk_edit_fields()]

    def validate_bulk_edit_fields(self) -> None:
        form_fields = set(self.get_form_fields())
        for name in self.get_bulk_edit_fields():
            if name not in form_fields:
                raise ValueError(
                    f"{type(self).__name__}.bulk_edit_fields names {name!r}, which is not one of its form fields."
                )
            if self.is_readonly(name, None):
                raise ValueError(f"{type(self).__name__}.bulk_edit_fields names {name!r}, which is read-only.")

    @action(
        label=N_("Delete selected"),
        confirm=N_("Delete the selected records? This cannot be undone."),
        permission="delete",
        where="list",
    )
    async def delete_selected(self, objects: Sequence[Any], principal: Principal | None) -> str | None:
        deleted = 0
        for obj in objects:
            try:
                await maybe_await(self.delete(obj))
            except Exception as exc:
                # Stop at the first failure so the user can tell which records survived.
                # Translators: a bulk delete stopped part-way. %(deleted)d of
                # %(total)d records were deleted; %(error)s is the underlying error.
                failure = gettext("Deleted %(deleted)d of %(total)d, then failed: %(error)s")
                raise ActionError(
                    failure % {"deleted": deleted, "total": len(objects), "error": _error_text(exc)},
                    done=objects[:deleted],
                ) from exc
            deleted += 1
        return ngettext("Deleted %(num)d record.", "Deleted %(num)d records.", deleted) % {"num": deleted}

    @action(
        label=N_("Edit selected"),
        permission="update",
        where="list",
        form=lambda model_admin: model_admin.get_bulk_edit_form(),
    )
    async def bulk_edit(
        self, objects: Sequence[Any], principal: Principal | None, data: dict[str, Any]
    ) -> str | None:
        return await maybe_await(self.bulk_update(objects, data, principal))

    async def bulk_update(
        self, objects: Sequence[Any], data: dict[str, Any], principal: Principal | None
    ) -> str | None:
        updated = 0
        for obj in objects:
            try:
                await maybe_await(self.update(obj, dict(data)))
            except Exception as exc:
                # Stop at the first failure and report how far it got, as delete_selected does.
                # Translators: a bulk edit stopped part-way. %(updated)d of
                # %(total)d records were updated; %(error)s is the underlying error.
                failure = gettext("Updated %(updated)d of %(total)d, then failed: %(error)s")
                raise ActionError(
                    failure % {"updated": updated, "total": len(objects), "error": _error_text(exc)},
                    done=objects[:updated],
                ) from exc
            updated += 1
        return ngettext("Updated %(num)d record.", "Updated %(num)d records.", updated) % {"num": updated}

    def get_template_candidates(self, view: str) -> list[str]:
        candidates: list[str] = []
        explicit = getattr(self, f"{view}_template", None)
        if explicit:
            candidates.append(explicit)
        candidates.append(f"admin/resource/{self.get_slug()}/{view}.html")
        candidates.append(f"admin/resource/{view}.html")
        return candidates

    def get_queryset(self) -> Any:
        raise NotImplementedError(
            f"{type(self).__name__} must implement get_queryset()."
        )

    def get_object(self, pk: Any) -> Any:
        raise NotImplementedError(f"{type(self).__name__} must implement get_object().")

    def create(self, data: dict[str, Any]) -> Any:
        raise NotImplementedError(f"{type(self).__name__} must implement create().")

    def update(self, obj: Any, data: dict[str, Any]) -> Any:
        raise NotImplementedError(f"{type(self).__name__} must implement update().")

    def delete(self, obj: Any) -> None:
        raise NotImplementedError(f"{type(self).__name__} must implement delete().")

    def validate(self, data: dict[str, Any]) -> dict[str, list[str]]:
        errors: dict[str, list[str]] = {}
        for name in self.get_form_fields():
            field_errors = self.get_field(name).validate(data.get(name))
            if field_errors:
                errors[name] = field_errors
        return errors
