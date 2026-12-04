from __future__ import annotations

import inspect
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal, TypeVar, overload

from polyadmin.core.auth import Principal

if TYPE_CHECKING:
    from polyadmin.core.field import Field

ActionWhere = Literal["list", "detail", "both"]
ACTION_WHERE: tuple[str, ...] = ("list", "detail", "both")

# Reserved: overriding ModelAdmin.delete_selected replaces the built-in.
DELETE_SELECTED_NAME = "delete_selected"

BULK_EDIT_NAME = "bulk_edit"


@dataclass(frozen=True)
class Download:
    filename: str
    content_type: str = "application/octet-stream"
    content: bytes | None = None
    stream: Iterator[bytes] | AsyncIterator[bytes] | None = None

    def __post_init__(self) -> None:
        if (self.content is None) == (self.stream is None):
            raise ValueError("Download needs exactly one of `content` or `stream`.")


@dataclass(frozen=True)
class ResultItem:
    label: str
    value: str
    copy: bool = False


@dataclass(frozen=True)
class ResultPage:
    title: str
    message: str = ""
    items: Sequence[ResultItem] = ()
    align: Literal["start", "center"] = "start"

    def __post_init__(self) -> None:
        if self.align not in ("start", "center"):
            raise ValueError(f"ResultPage align must be 'start' or 'center', not {self.align!r}.")


class ActionError(RuntimeError):
    # A RuntimeError so callers catching RuntimeError around the built-in bulk actions still do.
    def __init__(
        self,
        message: str,
        level: Literal["error", "warning"] = "error",
        done: Sequence[Any] = (),
    ) -> None:
        super().__init__(message)
        self.message = message
        self.level = level
        self.done = tuple(done)


class ActionFormError(Exception):
    def __init__(self, errors: dict[str, list[str]]) -> None:
        super().__init__(errors)
        self.errors = errors


ActionHandler = Callable[
    ..., Awaitable[str | None | Download | ResultPage] | str | None | Download | ResultPage
]

F = TypeVar("F", bound=Callable[..., Any])

_OPTIONS_ATTR = "__polyadmin_action__"


@dataclass(frozen=True)
class ActionOptions:
    label: str | None = None
    confirm: str | None = None
    permission: str | None = None
    where: ActionWhere = "both"
    form: Any = None
    submit_label: str | None = None


@dataclass(frozen=True)
class Action:
    name: str
    handler: ActionHandler
    label: str
    confirm: str | None = None
    permission: str | None = None
    where: ActionWhere = "both"
    form: tuple[Field, ...] | None = None
    submit_label: str | None = None


def _check_arity(fn: Callable[..., Any], *, has_form: bool) -> None:
    params = list(inspect.signature(fn).parameters.values())
    if any(p.kind is p.VAR_POSITIONAL for p in params):
        return
    positional = [p for p in params if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
    required = sum(1 for p in positional if p.default is p.empty)
    if has_form and not (required <= 4 <= len(positional)):
        raise TypeError(f"@action {fn.__name__}: a form action takes (self, objects, principal, data).")
    if not has_form and required >= 4:
        raise TypeError(f"@action {fn.__name__}: takes `data` but declares no form.")


@overload
def action(func: F, /) -> F: ...


@overload
def action(
    *,
    label: str | None = None,
    confirm: str | None = None,
    permission: str | None = None,
    where: ActionWhere = "both",
    form: Any = None,
    submit_label: str | None = None,
) -> Callable[[F], F]: ...


def action(
    func: F | None = None,
    /,
    *,
    label: str | None = None,
    confirm: str | None = None,
    permission: str | None = None,
    where: ActionWhere = "both",
    form: Any = None,
    submit_label: str | None = None,
) -> F | Callable[[F], F]:
    # Returns the function unchanged so type checkers keep seeing the method.
    if where not in ACTION_WHERE:
        raise ValueError(f"@action: where must be one of {ACTION_WHERE}, not {where!r}.")
    if form is not None and confirm is not None:
        raise ValueError("@action: a form action cannot also take `confirm`; the form page is the confirmation.")
    options = ActionOptions(
        label=label, confirm=confirm, permission=permission, where=where, form=form, submit_label=submit_label
    )

    def decorate(fn: F) -> F:
        _check_arity(fn, has_form=form is not None)
        setattr(fn, _OPTIONS_ATTR, options)
        return fn

    return decorate(func) if func is not None else decorate


def collect_actions(model_admin: Any) -> list[Action]:
    # Walked base-first, so a subclass's actions follow its base's.
    found: dict[str, ActionOptions] = {}
    for klass in reversed(type(model_admin).__mro__):
        for name, member in vars(klass).items():
            options = getattr(member, _OPTIONS_ATTR, None)
            if isinstance(options, ActionOptions):
                found[name] = options
    return [
        Action(
            name=name,
            handler=getattr(model_admin, name),
            label=options.label or name.replace("_", " ").title(),
            confirm=options.confirm,
            permission=options.permission,
            where=options.where,
            form=_resolve_form(options.form, model_admin),
            submit_label=options.submit_label,
        )
        for name, options in found.items()
    ]


def _resolve_form(form: Any, model_admin: Any) -> tuple[Field, ...] | None:
    if form is None:
        return None
    return tuple(form(model_admin) if callable(form) else form)
