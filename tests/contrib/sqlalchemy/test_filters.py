import asyncio
from datetime import date, timedelta

import pytest

from polyadmin.core.filter import (
    AllValuesFilter,
    Filter,
    NumericRangeFilter,
    RelatedOnlyFilter,
    SimpleListFilter,
)
from polyadmin.core.query import ListRequest
from tests.contrib.sqlalchemy.models import Author, AuthorAdmin, Book, BookAdmin, Kind, make_session_factory, seed


@pytest.fixture
def factory(tmp_path):
    return make_session_factory(tmp_path / "db.sqlite")


def _names(admin, **filters):
    rows, _ = asyncio.run(admin.list_page(ListRequest(filters=filters)))
    return sorted(row.name for row in rows)


def test_boolean_filter_false_includes_null(factory):
    seed(factory, Author(name="on", active=True), Author(name="off", active=False), Author(name="unknown", active=None))
    admin = AuthorAdmin(factory)
    assert _names(admin, active="true") == ["on"]
    assert _names(admin, active="false") == ["off", "unknown"]


def test_choice_filter_coerces_to_the_enum(factory):
    seed(factory, Author(name="f", kind=Kind.FICTION), Author(name="s", kind=Kind.SCIENCE))
    assert _names(AuthorAdmin(factory), kind="science") == ["s"]


def test_choice_filter_with_an_uncoercible_value_matches_nothing(factory):
    seed(factory, Author(name="f", kind=Kind.FICTION))
    assert _names(AuthorAdmin(factory), kind="bogus") == []


def test_empty_filter_treats_blank_strings_as_empty(factory):
    seed(factory, Author(name="none"), Author(name="blank", nickname=""), Author(name="set", nickname="x"))
    admin = AuthorAdmin(factory)
    assert _names(admin, nickname="empty") == ["blank", "none"]
    assert _names(admin, nickname="notempty") == ["set"]


def test_date_filter_uses_the_half_open_window(factory):
    today = date.today()
    seed(factory, Author(name="today", born=today), Author(name="old", born=today - timedelta(days=400)))
    assert _names(AuthorAdmin(factory), born="today") == ["today"]


def test_relation_filter_narrows_by_the_related_pk(factory):
    tolstoy, gogol = Author(name="Tolstoy"), Author(name="Gogol")
    seed(factory, Book(title="War and Peace", author=tolstoy), Book(title="Dead Souls", author=gogol))
    rows, _ = asyncio.run(BookAdmin(factory).list_page(ListRequest(filters={"author": "1"})))
    assert [row.title for row in rows] == ["War and Peace"]


def test_relation_filter_with_a_non_numeric_pk_matches_nothing(factory):
    seed(factory, Book(title="War and Peace", author=Author(name="Tolstoy")))
    rows, _ = asyncio.run(BookAdmin(factory).list_page(ListRequest(filters={"author": "abc"})))
    assert rows == []


class CustomFilter(Filter):
    def choices_with_labels(self):
        return [("", "All")]


def test_untranslatable_filter_fails_at_construction():
    class Broken(AuthorAdmin):
        filters = (CustomFilter("name"),)

    with pytest.raises(TypeError, match="no SQL translation"):
        Broken(lambda: None)


def _values(admin, name):
    return asyncio.run(admin.filter_values(name))


def test_filter_values_are_distinct_and_skip_null(factory):
    seed(factory, Author(name="a", nickname="x"), Author(name="b", nickname="x"), Author(name="c"))
    assert _values(AuthorAdmin(factory), "nickname") == ["x"]


def test_filter_values_of_relationships_are_the_referenced_pks(factory):
    tolstoy = Author(name="Tolstoy")
    seed(factory, Author(name="Unused"), Book(title="War and Peace", author=tolstoy), Book(title="Anna", author=tolstoy), Book(title="Orphan"))
    assert sorted(_values(BookAdmin(factory), "author")) == [2]
    assert sorted(_values(AuthorAdmin(factory), "books")) == [1, 2]


class NumbersAdmin(AuthorAdmin):
    filters = (AllValuesFilter("nickname"), NumericRangeFilter("id"), RelatedOnlyFilter("books"))


def test_all_values_filter_matches_the_value(factory):
    seed(factory, Author(name="a", nickname="x"), Author(name="b", nickname="y"))
    assert _names(NumbersAdmin(factory), nickname="y") == ["b"]


def test_numeric_range_filter_is_inclusive_and_one_sided(factory):
    seed(factory, *(Author(name=str(i)) for i in range(1, 6)))
    admin = NumbersAdmin(factory)
    assert _names(admin, id="2:4") == ["2", "3", "4"]
    assert _names(admin, id="4:") == ["4", "5"]
    assert _names(admin, id=":1.5") == ["1"]
    assert _names(admin, id="nope:") == ["1", "2", "3", "4", "5"]


class SimpleNickname(SimpleListFilter):
    name = "nickname"

    def lookups(self):
        return [("set", "Set")]

    def filter(self, objects, value, model_admin):
        return [obj for obj in objects if obj.nickname]

    def clause(self, model_admin, value):
        return model_admin.model.nickname.is_not(None)


def test_simple_list_filter_with_a_clause_filters_in_sql_and_ignores_unknown_values(factory):
    class Admin(AuthorAdmin):
        filters = (SimpleNickname(),)

    seed(factory, Author(name="a", nickname="x"), Author(name="b"))
    assert _names(Admin(factory), nickname="set") == ["a"]
    assert _names(Admin(factory), nickname="bogus") == ["a", "b"]


def test_simple_list_filter_without_a_clause_fails_at_construction():
    class NoClause(SimpleListFilter):
        name = "nickname"

        def lookups(self):
            return []

    class Broken(AuthorAdmin):
        filters = (NoClause(),)

    with pytest.raises(TypeError, match="no SQL translation"):
        Broken(lambda: None)


def test_filter_values_of_an_enum_column_are_its_stored_values(factory):
    seed(factory, Author(name="f", kind=Kind.FICTION))
    assert _values(AuthorAdmin(factory), "kind") == ["fiction"]
