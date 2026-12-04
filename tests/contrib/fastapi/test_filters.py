from datetime import date

from fastapi import FastAPI
from fastapi.testclient import TestClient

from polyadmin.core.admin import Admin
from polyadmin.core.field import DateField, DecimalField, StringField
from polyadmin.core.filter import (
    EMPTY_FILTER_NOT_EMPTY,
    AllValuesFilter,
    DateFilter,
    EmptyFilter,
    Filter,
    NumericRangeFilter,
    SimpleListFilter,
)
from polyadmin.core.query import RANGE_FOR_FIELD, RANGE_FROM_FIELD, RANGE_TO_FIELD
from polyadmin.contrib.fastapi.router import create_router
from polyadmin.ui import ui
from tests.core.test_model_admin import InMemoryUserAdmin


class HostDomainFilter(Filter):
    def choices_with_labels(self):
        return [("", "All"), ("example.com", "example.com"), ("other.test", "other.test")]

    def apply(self, objects, raw_value, model_admin):
        if not raw_value:
            return objects
        field = model_admin.get_field("email")
        return [obj for obj in objects if str(field.get_value(obj)).endswith("@" + raw_value)]


def _client(user_admin):
    admin = Admin(model_admins=[user_admin])
    app = FastAPI()
    app.include_router(create_router(admin, base_path="/admin"), prefix="/admin")
    return TestClient(app)


def test_a_host_defined_filter_narrows_the_list_and_its_export():
    user_admin = InMemoryUserAdmin()
    user_admin.filters = [HostDomainFilter("domain")]
    user_admin.create({"email": "keep@example.com"})
    user_admin.create({"email": "drop@other.test"})
    client = _client(user_admin)

    page = client.get("/admin/users", params={"filter[domain]": "example.com"}).text
    assert "keep@example.com" in page, "the host filter dropped a row it should have kept"
    assert "drop@other.test" not in page, "the host filter kept a row it should have dropped"
    assert "other.test" in page, "the host filter's own choices are not in the panel"

    csv = client.get("/admin/users/export/csv", params={"filter[domain]": "example.com"}).text
    assert "keep@example.com" in csv and "drop@other.test" not in csv, (
        f"the export ignored the host filter:\n{csv}"
    )


class RangeUserAdmin(InMemoryUserAdmin):
    list_display = ["id", "email", "joined"]
    fields = [*InMemoryUserAdmin.fields, DateField("joined")]
    filters = [DateFilter("joined")]


def _range_admin():
    return RangeUserAdmin()


def test_the_date_filter_panel_offers_a_range_form():
    user_admin = _range_admin()
    user_admin.create({"email": "a@example.com"})
    page = _client(user_admin).get(
        "/admin/users", params={"search": "a", "sort": "-email"}
    ).text

    assert f'name="{RANGE_FROM_FIELD}"' in page, "no range form in the panel"
    for want in ('name="search" value="a"', 'name="sort" value="-email"'):
        assert want in page, f"the range form does not carry {want}"


def test_a_range_submission_narrows_the_list():
    user_admin = _range_admin()
    inside = user_admin.create({"email": "inside@example.com"})
    outside = user_admin.create({"email": "outside@example.com"})
    inside.joined = date(2026, 2, 1)
    outside.joined = date(2025, 2, 1)

    page = _client(user_admin).get(
        "/admin/users",
        params={RANGE_FOR_FIELD: "joined", RANGE_FROM_FIELD: "2026-01-01", RANGE_TO_FIELD: ""},
    ).text
    assert "inside@example.com" in page, "the range dropped a row inside it"
    assert "outside@example.com" not in page, "the range kept a row outside it"


def test_the_panel_prefills_a_range_it_is_showing():
    page = _client(_range_admin()).get(
        "/admin/users", params={"filter[joined]": "2026-01-01:2026-03-01"}
    ).text
    assert 'value="2026-01-01"' in page and 'value="2026-03-01"' in page, (
        "the panel did not prefill the range it is filtering by"
    )


def test_a_set_range_counts_as_an_active_filter():
    user_admin = _range_admin()
    user_admin.create({"email": "a@example.com"})
    page = _client(user_admin).get(
        "/admin/users", params={"filter[joined]": "2026-01-01:2026-03-01"}
    ).text

    assert ui("filter-panel", "count") in page, "a set range is not counted in the Filters badge"
    assert "Clear all" in page, "no Clear-all control while a range is set"


def test_the_new_filters_narrow_the_export_too():
    class ExportAdmin(RangeUserAdmin):
        filters = [EmptyFilter("email"), DateFilter("joined")]

    user_admin = ExportAdmin()
    blank = user_admin.create({"email": ""})
    filled = user_admin.create({"email": "filled@example.com"})
    blank.joined = date(2026, 2, 1)
    filled.joined = date(2026, 2, 1)
    client = _client(user_admin)

    for name, params, want, not_want in (
        ("empty", {"filter[email]": EMPTY_FILTER_NOT_EMPTY}, "filled@example.com", None),
        ("range", {"filter[joined]": "2026-01-01:2026-03-01"}, "filled@example.com", None),
        ("range excludes", {"filter[joined]": "2025-01-01:2025-03-01"}, None, "filled@example.com"),
    ):
        csv = client.get("/admin/users/export/csv", params=params).text
        if want is not None:
            assert want in csv, f"{name}: export dropped {want!r}\n{csv}"
        if not_want is not None:
            assert not_want not in csv, f"{name}: export kept {not_want!r}\n{csv}"


class PlanUserAdmin(InMemoryUserAdmin):
    list_display = ["id", "email", "plan", "balance"]
    fields = [*InMemoryUserAdmin.fields, StringField("plan"), DecimalField("balance")]
    filters = [AllValuesFilter("plan"), NumericRangeFilter("balance")]


def _plan_admin(*rows):
    user_admin = PlanUserAdmin()
    for email, plan, balance in rows:
        user = user_admin.create({"email": email})
        user.plan, user.balance = plan, balance
    return user_admin


def test_an_all_values_filter_offers_the_values_present():
    page = _client(_plan_admin(("a@example.com", "Pro", 1), ("b@example.com", None, 2))).get(
        "/admin/users"
    ).text
    assert "filter%5Bplan%5D=Pro" in page, "the values filter does not offer a present value"
    assert "filter%5Bplan%5D=None" not in page, "the values filter offered a blank"


def test_a_numeric_range_submission_narrows_the_list_and_prefills_the_form():
    client = _client(
        _plan_admin(("poor@example.com", "Free", 100), ("rich@example.com", "Pro", 5000))
    )
    page = client.get(
        "/admin/users",
        params={RANGE_FOR_FIELD: "balance", RANGE_FROM_FIELD: "2000", RANGE_TO_FIELD: ""},
    ).text
    assert "rich@example.com" in page and "poor@example.com" not in page
    assert 'type="number"' in page, "no number inputs in the range form"
    assert 'value="2000"' in page, "the min bound was not prefilled"


class BillingFilter(SimpleListFilter):
    name = "plan"
    label = "Billing"

    def lookups(self):
        return [("paid", "Paid"), ("free", "Free")]

    def filter(self, objects, value, model_admin):
        return [obj for obj in objects if (obj.plan != "Free") == (value == "paid")]


def test_a_simple_list_filter_renders_its_lookups_and_narrows():
    user_admin = _plan_admin(("poor@example.com", "Free", 1), ("rich@example.com", "Pro", 2))
    user_admin.filters = [BillingFilter()]
    client = _client(user_admin)

    assert "filter%5Bplan%5D=paid" in client.get("/admin/users").text
    page = client.get("/admin/users", params={"filter[plan]": "paid"}).text
    assert "rich@example.com" in page and "poor@example.com" not in page
