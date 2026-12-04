from __future__ import annotations

from collections.abc import Callable
from typing import Any

ONE = "one"
MANY = "many"


class Relation:
    def __init__(
        self,
        name: str,
        *,
        target: str,
        display_field: str = "id",
        cardinality: str = ONE,
        get_related: Callable[[Any], Any] | None = None,
    ) -> None:
        self.name = name
        self.target = target
        self.display_field = display_field
        self.cardinality = cardinality
        self.get_related = get_related

    def get_value(self, obj: Any) -> Any:
        if self.get_related is not None:
            return self.get_related(obj)
        return getattr(obj, self.name, None)
