from __future__ import annotations

from datetime import date

from models import Organization, OrganizationRepository, UserRepository

from polyadmin import (
    DateField,
    DecimalField,
    DeleteGroup,
    DeletePreview,
    ModelAdmin,
    StringField,
)
from polyadmin.core.filter import DateFilter, NumericRangeFilter
from polyadmin.core.inline import TabularInline


def _valid_founded_date(value):
    # parse_form_value does no date parsing, so dates are checked here.
    if not isinstance(value, str) or value == "":
        return
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError("Enter a valid date.") from None


def _valid_balance(value):
    if isinstance(value, str) and value != "":
        raise ValueError("Enter a valid number.")


class OrganizationAdmin(ModelAdmin):
    model = Organization

    category = "Directory"

    list_display = ["id", "name", "founded", "balance"]
    form_fields = ["name", "founded", "balance"]
    search_fields = ["name"]
    fields = [
        StringField("name", required=True),
        DateField("founded", validators=[_valid_founded_date]),
        DecimalField("balance", validators=[_valid_balance]),
    ]
    inlines = [TabularInline("users", "organization")]

    filters = [DateFilter("founded"), NumericRangeFilter("balance")]
    save_as = True
    list_display_links = ["name"]

    def __init__(self, repository: OrganizationRepository, users: UserRepository) -> None:
        super().__init__()
        self.repository = repository
        self.users = users

    def delete_preview(self, objects):
        members = self._members(objects)
        return DeletePreview(cascades=[DeleteGroup(resource="users", objects=members, total=len(members))])

    def delete(self, obj):
        for user in self._members([obj]):
            self.users.delete(user)
        self.repository.delete(obj)

    def _members(self, objects):
        doomed = {o.id for o in objects}
        return self.users.matching(lambda u: u.organization is not None and u.organization.id in doomed)

    def get_queryset(self):
        return self.repository.list()

    def get_object(self, pk):
        try:
            return self.repository.get(int(pk))
        except (TypeError, ValueError):
            return None

    def create(self, data):
        return self.repository.create(
            name=data["name"],
            founded=_parse_founded(data.get("founded")),
            balance=_parse_balance(data.get("balance")),
        )

    def update(self, obj, data):
        return self.repository.update(
            obj,
            name=data["name"],
            founded=_parse_founded(data.get("founded")),
            balance=_parse_balance(data.get("balance")),
        )


def _parse_founded(value):
    if not value:
        return None
    return date.fromisoformat(value)


def _parse_balance(value):
    return value if value is not None else 0.0
