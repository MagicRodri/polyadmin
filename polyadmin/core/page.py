from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from polyadmin.i18n import N_

# String-quoted: core must not import adapter code.
PageHandler = Callable[["PageContext"], Awaitable[Any]]  # noqa: F821


# Named AdminPage to avoid colliding with polyadmin.core.pagination.Page.
class AdminPage:
    def __init__(
        self,
        path: str,
        handler: PageHandler,
        *,
        label: str | None = None,
        category: str | None = None,
        icon: str = "collection",
        permission: str | None = None,
        methods: tuple[str, ...] = ("GET", "POST"),
        show_in_nav: bool = True,
    ) -> None:
        if not path.startswith("/"):
            raise ValueError(f"AdminPage path must start with '/': {path!r}")
        self.path = path
        self.handler = handler
        self.label = label or _default_label(path)
        self.category = category
        self.icon = icon
        self.permission = permission or _default_permission(path)
        self.methods = tuple(m.upper() for m in methods)
        self.show_in_nav = show_in_nav


def _default_label(path: str) -> str:
    last = path.strip("/").rsplit("/", 1)[-1]
    if not last:
        return N_("Page")
    return last.replace("-", " ").replace("_", " ").title()


def _default_permission(path: str) -> str:
    return "page." + path.strip("/").replace("/", ".")
