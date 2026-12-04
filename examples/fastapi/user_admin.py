from __future__ import annotations

from collections.abc import Sequence

from models import OrganizationRepository, RoleRepository, User, UserRepository

from polyadmin import BooleanField, Download, EmailField, EnumField, ModelAdmin
from polyadmin.core.action import action
from polyadmin.core.auth import Principal
from polyadmin.core.field import ForeignKeyField, ManyToManyField
from polyadmin.core.filter import BooleanFilter, EmptyFilter, Filter, RelationFilter
from polyadmin.core.model_admin import Fieldset
from polyadmin.core.relation import Relation

ORGANIZATION_RELATION = Relation(
    "organization", target="organizations", display_field="name"
)
ROLES_RELATION = Relation(
    "roles", target="roles", display_field="name", cardinality="many"
)


class PlanFilter(Filter):
    def choices_with_labels(self):
        return [("", "All"), ("paid", "Paid"), ("free", "Free")]

    def apply(self, objects, raw_value, model_admin):
        if not raw_value:
            return objects
        field = model_admin.get_field("plan")
        return [
            obj for obj in objects if (field.get_value(obj) != "Free") == (raw_value == "paid")
        ]


class UserAdmin(ModelAdmin):
    model = User

    category = "Directory"

    list_display = ["id", "email", "is_active", "plan", "organization"]
    detail_fields = ["id", "email", "is_active", "plan", "organization", "roles"]
    # roles stays off the list: a many-to-many column costs a lookup per row.
    fieldsets = [
        Fieldset(fields=["email", "is_active"]),
        Fieldset(
            title="Membership",
            description="Where this user belongs and what they may do.",
            fields=["plan", "organization", "roles"],
        ),
    ]
    search_fields = ["email"]
    filters = [
        BooleanFilter("is_active"),
        RelationFilter("organization"),
        RelationFilter("roles"),
        EmptyFilter("organization"),
        PlanFilter("plan"),
    ]
    autocomplete_fields = ["organization"]
    def _set_active(self, objects: Sequence[User], active: bool) -> str:
        # In-memory repositories hold the objects themselves, so mutating in place persists.
        for obj in objects:
            obj.is_active = active
        verb = "Activated" if active else "Deactivated"
        return f"{verb} {len(objects)} user(s)."

    @action(label="Activate")
    def activate(self, objects: Sequence[User], principal: Principal | None) -> str | None:
        return self._set_active(objects, True)

    @action(label="Deactivate", confirm="Deactivate the selected users?")
    def deactivate(self, objects: Sequence[User], principal: Principal | None) -> str | None:
        return self._set_active(objects, False)

    @action(
        label="Assign organization",
        form=[ForeignKeyField("organization", relation=ORGANIZATION_RELATION, required=True)],
        submit_label="Assign",
    )
    def assign_organization(self, objects: Sequence[User], principal: Principal | None, data) -> str | None:
        organization = self._resolve_organization(data)
        for obj in objects:
            obj.organization = organization
        return f"Assigned {len(objects)} user(s) to {organization.name}."

    @action(label="Export emails")
    def export_emails(self, objects: Sequence[User], principal: Principal | None) -> Download:
        lines = ["email", *(obj.email for obj in objects)]
        return Download("users.csv", "text/csv", content="\n".join(lines).encode())

    detail_actions = ["deactivate"]
    # update() receives only the ticked fields, so it keeps whatever is absent.
    bulk_edit_fields = ["is_active", "plan", "organization"]
    fields = [
        EmailField("email", required=True,
                   help_text="Used to sign in, and the address notifications go to."),
        BooleanField("is_active", default=True,
                     help_text="Inactive users keep their data but cannot sign in."),
        EnumField("plan", choices=["Free", "Pro", "Enterprise"], default="Free",
                  help_text="Determines feature limits and billing tier."),
        ForeignKeyField("organization", relation=ORGANIZATION_RELATION),
        ManyToManyField("roles", relation=ROLES_RELATION),
    ]

    def __init__(
        self,
        repository: UserRepository,
        organization_repository: OrganizationRepository,
        role_repository: RoleRepository,
    ) -> None:
        super().__init__()
        self.repository = repository
        self.organization_repository = organization_repository
        self.role_repository = role_repository

    def get_queryset(self):
        return self.repository.list()

    def get_object(self, pk):
        try:
            return self.repository.get(int(pk))
        except (TypeError, ValueError):
            return None

    def _resolve_organization(self, data):
        pk = data.get("organization")
        if not pk:
            return None
        return self.organization_repository.get(int(pk))

    def _resolve_roles(self, data):
        resolved = []
        for pk in data.get("roles") or []:
            try:
                role = self.role_repository.get(int(pk))
            except (TypeError, ValueError):
                continue
            if role is not None:
                resolved.append(role)
        return resolved

    def create(self, data):
        return self.repository.create(
            email=data["email"],
            is_active=bool(data.get("is_active")),
            plan=data.get("plan") or "Free",
            organization=self._resolve_organization(data),
            roles=self._resolve_roles(data),
        )

    def update(self, obj, data):
        return self.repository.update(
            obj,
            email=data.get("email"),
            is_active=data.get("is_active"),
            plan=data.get("plan"),
            organization=self._resolve_organization(data) if "organization" in data else obj.organization,
            roles=self._resolve_roles(data) if "roles" in data else obj.roles,
        )

    def delete(self, obj):
        self.repository.delete(obj)
