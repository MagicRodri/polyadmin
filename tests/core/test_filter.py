import asyncio
from datetime import date, datetime
from decimal import Decimal

import pytest

from polyadmin.core.field import DecimalField, ForeignKeyField, ManyToManyField, StringField
from polyadmin.core.filter import (
    DATE_FILTER_PAST_7_DAYS,
    DATE_FILTER_TODAY,
    EMPTY_FILTER_EMPTY,
    EMPTY_FILTER_NOT_EMPTY,
    FILTER_KIND_DATE_RANGE,
    FILTER_KIND_NUMBER_RANGE,
    FILTER_KIND_RELATION,
    FILTER_KIND_VALUES,
    AllValuesFilter,
    BooleanFilter,
    ChoiceFilter,
    DateFilter,
    EmptyFilter,
    NumericRangeFilter,
    RelatedOnlyFilter,
    RelationFilter,
    SimpleListFilter,
    date_filter_range,
    date_filter_range_values,
    distinct_choice_values,
    is_empty_value,
    numeric_filter_range,
    numeric_filter_range_values,
)
from polyadmin.core.model_admin import ModelAdmin
from polyadmin.core.query import afilter_values, fold_range_params
from polyadmin.core.relation import MANY, ONE, Relation
from tests.core.test_model_admin import InMemoryUserAdmin, User


def test_boolean_filter_true():
    admin = InMemoryUserAdmin()
    active = admin.create({"email": "a@example.com", "is_active": True})
    admin.create({"email": "b@example.com", "is_active": False})

    filt = BooleanFilter("is_active")
    result = filt.apply(admin.get_queryset(), "true", admin)
    assert result == [active]


def test_boolean_filter_empty_value_is_noop():
    admin = InMemoryUserAdmin()
    admin.create({"email": "a@example.com", "is_active": True})
    admin.create({"email": "b@example.com", "is_active": False})

    filt = BooleanFilter("is_active")
    assert filt.apply(admin.get_queryset(), "", admin) == admin.get_queryset()


def test_boolean_filter_choices():
    filt = BooleanFilter("is_active")
    assert filt.choices_with_labels() == [("", "All"), ("true", "Yes"), ("false", "No")]


class RoleUser:
    def __init__(self, role):
        self.role = role


class RoleAdmin(ModelAdmin):
    model = User
    fields = [StringField("role")]


def test_choice_filter():
    role_admin = RoleAdmin()
    objects = [RoleUser("admin"), RoleUser("member")]

    filt = ChoiceFilter("role", choices=["admin", "member"])
    result = filt.apply(objects, "admin", role_admin)

    assert len(result) == 1 and result[0].role == "admin"
    assert filt.choices_with_labels() == [("", "All"), ("admin", "admin"), ("member", "member")]


@pytest.mark.parametrize(
    ("value", "empty"),
    [
        (None, True),
        ("", True),
        ([], True),
        ({}, True),
        (datetime.min, True),  # noqa: DTZ901 -- a sentinel, see is_empty_value
        (0, False),
        (False, False),
        ("0", False),
        ("hi", False),
    ],
)
def test_zero_is_a_value_not_an_absence(value, empty):
    assert is_empty_value(value) is empty


def test_empty_filter_keeps_only_blanks():
    admin = InMemoryUserAdmin()
    blank = admin.create({"email": ""})
    filled = admin.create({"email": "a@example.com"})
    objects = admin.get_queryset()

    filt = EmptyFilter("email")
    assert filt.apply(objects, EMPTY_FILTER_EMPTY, admin) == [blank]
    assert filt.apply(objects, EMPTY_FILTER_NOT_EMPTY, admin) == [filled]
    assert filt.apply(objects, "nonsense", admin) == objects
    assert filt.apply(objects, "", admin) == objects


def test_empty_filter_offers_its_three_choices():
    assert EmptyFilter("notes").choices_with_labels() == [
        ("", "All"),
        (EMPTY_FILTER_EMPTY, "Empty"),
        (EMPTY_FILTER_NOT_EMPTY, "Not empty"),
    ]


def test_a_filter_without_a_control_kind_is_a_choice_list():
    for filt in (BooleanFilter("flag"), ChoiceFilter("notes", choices=["a"]), EmptyFilter("notes")):
        assert filt.control_kind == "", f"{type(filt).__name__} declares a control kind"


def test_a_custom_range_is_inclusive_of_both_ends():
    now = datetime(2026, 3, 15, 9, 30)  # noqa: DTZ001 -- the reader's own day
    window = date_filter_range("2026-01-01:2026-03-01", now)
    assert window is not None, "a well-formed range was rejected"
    start, end = window
    assert start == date(2026, 1, 1)
    assert end == date(2026, 3, 2)


def test_an_empty_range_end_means_through_today():
    now = datetime(2026, 3, 15, 9, 30)  # noqa: DTZ001
    assert date_filter_range("2026-01-01:", now) == (date(2026, 1, 1), date(2026, 3, 16))


@pytest.mark.parametrize(
    "raw",
    [
        ":2026-03-01",
        "2026-03-01:2026-01-01",
        "nonsense:2026-03-01",
        "2026-01-01:nonsense",
        "2026-01-01",
        "01/01/2026:01/03/2026",
    ],
)
def test_a_malformed_range_narrows_nothing(raw):
    assert date_filter_range(raw, datetime(2026, 3, 15, 9, 30)) is None  # noqa: DTZ001


def test_the_range_values_come_back_for_prefilling():
    assert date_filter_range_values("2026-01-01:2026-03-01") == ("2026-01-01", "2026-03-01")
    assert date_filter_range_values(DATE_FILTER_PAST_7_DAYS) is None


def test_date_filter_declares_the_range_control():
    assert DateFilter("founded").control_kind == FILTER_KIND_DATE_RANGE


def test_the_range_and_the_presets_share_one_parser():
    now = datetime(2026, 3, 15, 9, 30)  # noqa: DTZ001
    assert date_filter_range(DATE_FILTER_TODAY, now) == date_filter_range("2026-03-15:2026-03-15", now)


def test_the_range_form_folds_into_one_filter_value():
    admin = InMemoryUserAdmin()
    admin.filters = [DateFilter("joined")]
    filters = {"other": "kept"}
    fold_range_params(admin, filters, "joined", "2026-01-01", "2026-03-01")
    assert filters["joined"] == "2026-01-01:2026-03-01"
    assert filters["other"] == "kept", "folding clobbered another filter"


def test_the_range_form_ignores_an_undeclared_filter():
    admin = InMemoryUserAdmin()
    admin.filters = [DateFilter("joined")]
    filters = {}
    fold_range_params(admin, filters, "sneaky", "2026-01-01", "2026-03-01")
    assert filters == {}


def test_an_empty_range_form_clears_the_filter():
    admin = InMemoryUserAdmin()
    admin.filters = [DateFilter("joined")]
    filters = {"joined": "7d"}
    fold_range_params(admin, filters, "joined", "", "")
    assert "joined" not in filters


class Target:
    def __init__(self, id, name):
        self.id = id
        self.name = name


class Row:
    def __init__(self, id, org=None, teams=None):
        self.id = id
        self.org = org
        self.teams = teams if teams is not None else []


class RowAdmin(ModelAdmin):
    model = Row
    list_display = ["id", "org"]
    fields = [
        ForeignKeyField(
            "org", relation=Relation("org", target="orgs", display_field="name", cardinality=ONE)
        ),
        ManyToManyField(
            "teams", relation=Relation("teams", target="orgs", display_field="name", cardinality=MANY)
        ),
    ]


def test_relation_filter_matches_the_related_primary_key():
    admin = RowAdmin()
    kept = Row(1, org=Target(7, "Acme"))
    dropped = Row(2, org=Target(8, "Other"))
    unset = Row(3)
    objects = [kept, dropped, unset]

    assert RelationFilter("org").apply(objects, "7", admin) == [kept]
    assert RelationFilter("org").apply(objects, "0", admin) == []


def test_relation_filter_matches_any_member_of_a_many_relation():
    admin = RowAdmin()
    platform, security = Target(9, "Platform"), Target(10, "Security")
    kept = Row(1, teams=[security, platform])
    dropped = Row(2, teams=[security])

    assert RelationFilter("teams").apply([kept, dropped], "9", admin) == [kept]


def test_relation_filter_honours_a_custom_pk_resolver():
    admin = RowAdmin()
    kept = Row(1, org=Target(7, "Acme"))
    dropped = Row(2, org=Target(8, "Other"))

    filt = RelationFilter("org", related_pk=lambda related: related.name)
    assert filt.apply([kept, dropped], "Acme", admin) == [kept]


def test_relation_filter_leaves_its_choices_to_the_adapter():
    assert RelationFilter("org").choices_with_labels() == [("", "All")]
    assert RelationFilter("org").control_kind == FILTER_KIND_RELATION


def test_relation_filter_with_no_value_narrows_nothing():
    admin = RowAdmin()
    objects = [Row(1, org=Target(7, "Acme")), Row(2)]
    assert RelationFilter("org").apply(objects, "", admin) == objects


def test_choice_filter_accepts_value_label_pairs():
    filt = ChoiceFilter("status", choices=[(1, "Активен"), (2, "Приостановлен")])
    assert filt.choices_with_labels() == [("", "All"), ("1", "Активен"), ("2", "Приостановлен")]
    assert filt.values() == ["1", "2"]


def test_choice_filter_bare_values_are_their_own_labels():
    filt = ChoiceFilter("role", choices=["admin", "member"])
    assert filt.choices_with_labels() == [("", "All"), ("admin", "admin"), ("member", "member")]
    assert filt.values() == ["admin", "member"]


def test_choice_filter_accepts_list_pairs():
    filt = ChoiceFilter("status", choices=[[1, "Активен"], ("2", "Приостановлен")])
    assert filt.choices_with_labels()[1:] == [("1", "Активен"), ("2", "Приостановлен")]


class Account:
    def __init__(self, id, plan=None, balance=None):
        self.id = id
        self.plan = plan
        self.balance = balance


class AccountAdmin(ModelAdmin):
    model = Account
    list_display = ["id", "plan", "balance"]
    fields = [StringField("plan"), DecimalField("balance")]

    def __init__(self, rows=()):
        super().__init__()
        self.rows = list(rows)

    def get_queryset(self):
        return self.rows


def test_distinct_choice_values_sorts_numbers_numerically():
    assert distinct_choice_values([10, 2, None, 2, ""]) == ["2", "10"]
    assert distinct_choice_values(["Pro", "Free", "Pro"]) == ["Free", "Pro"]


def test_all_values_filter_matches_the_string_form():
    free, pro = Account(1, plan="Free"), Account(2, plan="Pro")
    admin = AccountAdmin([free, pro])
    filt = AllValuesFilter("plan")

    assert filt.control_kind == FILTER_KIND_VALUES
    assert filt.choices_with_labels() == [("", "All")]
    assert filt.apply([free, pro], "Pro", admin) == [pro]
    assert filt.apply([free, pro], "", admin) == [free, pro]


def test_related_only_filter_narrows_like_a_relation_filter():
    admin = RowAdmin()
    kept = Row(1, org=Target(7, "Acme"))
    filt = RelatedOnlyFilter("org")

    assert filt.control_kind == FILTER_KIND_RELATION
    assert filt.apply([kept, Row(2)], "7", admin) == [kept]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("10:", (10.0, None)),
        (":5.5", (None, 5.5)),
        ("-3:4", (-3.0, 4.0)),
        ("a:1", None),
        ("5:1", None),
        (":", None),
        ("7", None),
        ("inf:", None),
    ],
)
def test_numeric_filter_range_parses_open_ends(raw, expected):
    assert numeric_filter_range(raw) == expected


def test_numeric_filter_range_values_keeps_both_halves():
    assert numeric_filter_range_values(":50") == ("", "50")
    assert numeric_filter_range_values("50") is None


def test_numeric_range_filter_is_inclusive_and_skips_bools_and_blanks():
    rows = [Account(i, balance=value) for i, value in enumerate([1, 5, Decimal(10), None, True])]
    admin = AccountAdmin(rows)
    filt = NumericRangeFilter("balance")

    assert filt.control_kind == FILTER_KIND_NUMBER_RANGE
    assert filt.choices_with_labels() == [("", "All")]
    assert filt.apply(rows, "5:10", admin) == rows[1:3]
    assert filt.apply(rows, "2:", admin) == rows[1:3]
    assert filt.apply(rows, "x:", admin) == rows
    assert filt.apply(rows, "", admin) == rows


class PaidFilter(SimpleListFilter):
    name = "plan"
    label = "Billing"

    def lookups(self):
        return [("paid", "Paid"), ("free", "Free")]

    def filter(self, objects, value, model_admin):
        return [obj for obj in objects if (obj.plan != "Free") == (value == "paid")]


def test_simple_list_filter_offers_its_lookups_and_ignores_unknown_values():
    free, pro = Account(1, plan="Free"), Account(2, plan="Pro")
    admin = AccountAdmin([free, pro])
    filt = PaidFilter()

    assert (filt.name, filt.label) == ("plan", "Billing")
    assert filt.choices_with_labels() == [("", "All"), ("paid", "Paid"), ("free", "Free")]
    assert filt.apply([free, pro], "paid", admin) == [pro]
    assert filt.apply([free, pro], "bogus", admin) == [free, pro]
    assert filt.apply([free, pro], "", admin) == [free, pro]
    assert PaidFilter("tier", label="Tier").name == "tier"


def test_filter_values_reads_plain_values_and_related_pks():
    class TeamRowAdmin(RowAdmin):
        def get_queryset(self):
            return [
                Row(1, teams=[Target(9, "Platform")]),
                Row(2, teams=[Target(9, "Platform"), Target(10, "Security")]),
            ]

    values = asyncio.run(afilter_values(TeamRowAdmin(), RelatedOnlyFilter("teams")))
    assert sorted(values, key=str) == ["10", "9", "9"]

    plans = asyncio.run(afilter_values(AccountAdmin([Account(1, plan="Pro")]), AllValuesFilter("plan")))
    assert plans == ["Pro"]


def test_filter_values_prefers_the_admin_hook():
    class HookedAdmin(AccountAdmin):
        async def filter_values(self, name):
            return [name]

    assert asyncio.run(afilter_values(HookedAdmin(), AllValuesFilter("plan"))) == ["plan"]
