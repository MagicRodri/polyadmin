from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import date, datetime, timedelta
from typing import Any, ClassVar

from polyadmin.core.relation import MANY
from polyadmin.i18n import N_


class Filter:
    control_kind: ClassVar[str] = ""

    def __init__(self, name: str, *, label: str | None = None):
        self.name = name
        self.label = label or name.replace("_", " ").title()

    def choices_with_labels(self) -> list[tuple[str, str]]:
        raise NotImplementedError

    def apply(self, objects: list[Any], raw_value: str, model_admin: Any) -> list[Any]:
        raise NotImplementedError


class BooleanFilter(Filter):
    def choices_with_labels(self) -> list[tuple[str, str]]:
        return [("", N_("All")), ("true", N_("Yes")), ("false", N_("No"))]

    def apply(self, objects, raw_value, model_admin):
        if not raw_value:
            return objects
        field = model_admin.get_field(self.name)
        want = raw_value.lower() in ("true", "1", "on", "yes")
        return [obj for obj in objects if bool(field.get_value(obj)) == want]


def _is_pair(choice: Any) -> bool:
    return (
        isinstance(choice, Sequence)
        and not isinstance(choice, str | bytes)
        and len(choice) == 2
    )


class ChoiceFilter(Filter):
    def __init__(self, name: str, *, choices: Sequence[Any], label: str | None = None):
        super().__init__(name, label=label)
        self.choices = [
            (str(choice[0]), str(choice[1]))
            if _is_pair(choice)
            else (str(choice), str(choice))
            for choice in choices
        ]

    def values(self) -> list[str]:
        return [value for value, _ in self.choices]

    def choices_with_labels(self) -> list[tuple[str, str]]:
        return [("", N_("All"))] + list(self.choices)

    def apply(self, objects, raw_value, model_admin):
        if not raw_value:
            return objects
        field = model_admin.get_field(self.name)
        return [obj for obj in objects if str(field.get_value(obj)) == raw_value]


FILTER_KIND_RELATION = "relation"
FILTER_KIND_DATE_RANGE = "daterange"

EMPTY_FILTER_EMPTY = "empty"
EMPTY_FILTER_NOT_EMPTY = "notempty"


def is_empty_value(value: Any) -> bool:
    if value is None:
        return True
    # Before the length checks: bool is a subclass of int, and False is not empty.
    if isinstance(value, bool | int | float):
        return False
    if isinstance(value, datetime):
        return value == datetime.min  # noqa: DTZ901
    if isinstance(value, date):
        return value == date.min
    if isinstance(value, str | list | tuple | set | dict):
        return len(value) == 0
    return False


class EmptyFilter(Filter):
    def choices_with_labels(self) -> list[tuple[str, str]]:
        return [
            ("", N_("All")),
            (EMPTY_FILTER_EMPTY, N_("Empty")),
            (EMPTY_FILTER_NOT_EMPTY, N_("Not empty")),
        ]

    def apply(self, objects, raw_value, model_admin):
        if raw_value == EMPTY_FILTER_EMPTY:
            want_empty = True
        elif raw_value == EMPTY_FILTER_NOT_EMPTY:
            want_empty = False
        else:
            return objects
        try:
            field = model_admin.get_field(self.name)
        except KeyError:
            return objects
        return [
            obj for obj in objects if is_empty_value(field.get_value(obj)) is want_empty
        ]


DATE_FILTER_TODAY = "today"
DATE_FILTER_PAST_7_DAYS = "7d"
DATE_FILTER_THIS_MONTH = "month"
DATE_FILTER_THIS_YEAR = "year"

DATE_FILTER_RANGE_FORMAT = "%Y-%m-%d"


def date_filter_range(raw_value: str, now: datetime) -> tuple[date, date] | None:
    day = now.date()
    if raw_value == DATE_FILTER_TODAY:
        return day, day + timedelta(days=1)
    if raw_value == DATE_FILTER_PAST_7_DAYS:
        # Inclusive of today, so "past 7 days" counts seven days.
        return day - timedelta(days=6), day + timedelta(days=1)
    if raw_value == DATE_FILTER_THIS_MONTH:
        start = day.replace(day=1)
        return start, (start + timedelta(days=32)).replace(day=1)
    if raw_value == DATE_FILTER_THIS_YEAR:
        return day.replace(month=1, day=1), day.replace(
            year=day.year + 1, month=1, day=1
        )

    # Custom range "<from>:<to>", inclusive of both ends.
    start_text, separator, end_text = raw_value.partition(":")
    # "Since the beginning of time" has no natural resolution.
    if not separator or not start_text:
        return None
    try:
        start = datetime.strptime(start_text, DATE_FILTER_RANGE_FORMAT).date()  # noqa: DTZ007
        # Resolved here because the form posts a blank end when scripting is off.
        end = (
            datetime.strptime(end_text, DATE_FILTER_RANGE_FORMAT).date()  # noqa: DTZ007
            if end_text
            else day
        )
    except ValueError:
        return None
    if end < start:
        return None
    return start, end + timedelta(days=1)


def date_filter_range_values(raw_value: str) -> tuple[str, str] | None:
    start_text, separator, end_text = raw_value.partition(":")
    if not separator or not start_text:
        return None
    return start_text, end_text


class DateFilter(Filter):
    control_kind: ClassVar[str] = FILTER_KIND_DATE_RANGE

    def choices_with_labels(self) -> list[tuple[str, str]]:
        return [
            ("", N_("Any date")),
            (DATE_FILTER_TODAY, N_("Today")),
            (DATE_FILTER_PAST_7_DAYS, N_("Past 7 days")),
            (DATE_FILTER_THIS_MONTH, N_("This month")),
            (DATE_FILTER_THIS_YEAR, N_("This year")),
        ]

    def apply(self, objects, raw_value, model_admin):
        window = date_filter_range(raw_value, datetime.now())  # noqa: DTZ005 -- the reader's own day
        if window is None:
            return objects
        start, end = window
        try:
            field = model_admin.get_field(self.name)
        except KeyError:
            return objects
        kept = []
        for obj in objects:
            value = field.get_value(obj)
            # Compared as dates so clock time cannot decide "today".
            if isinstance(value, datetime):
                value = value.date()
            if isinstance(value, date) and start <= value < end:
                kept.append(obj)
        return kept


class RelationFilter(Filter):
    control_kind: ClassVar[str] = FILTER_KIND_RELATION

    def __init__(
        self,
        name: str,
        *,
        label: str | None = None,
        related_pk: Callable[[Any], Any] | None = None,
    ):
        super().__init__(name, label=label)
        self.related_pk = related_pk

    def choices_with_labels(self) -> list[tuple[str, str]]:
        return [("", N_("All"))]

    def _pk(self, related: Any) -> str:
        if related is None:
            return ""
        pk = (
            self.related_pk(related)
            if self.related_pk
            else getattr(related, "id", None)
        )
        return "" if pk is None else str(pk)

    def apply(self, objects, raw_value, model_admin):
        if not raw_value:
            return objects
        try:
            field = model_admin.get_field(self.name)
        except KeyError:
            return objects
        relation = getattr(field, "relation", None)
        if relation is None:
            return objects
        many = relation.cardinality == MANY
        kept = []
        for obj in objects:
            related = relation.get_value(obj)
            if related is None:
                continue
            if not many:
                if self._pk(related) == raw_value:
                    kept.append(obj)
            elif any(self._pk(member) == raw_value for member in related):
                kept.append(obj)
        return kept
