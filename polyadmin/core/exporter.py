from __future__ import annotations

import csv
import io
from collections.abc import Iterable, Iterator
from typing import Any

from polyadmin.core.admin import Admin
from polyadmin.core.field import Field
from polyadmin.core.model_admin import ModelAdmin


def cell_value(admin: Admin, field: Field, obj: Any) -> Any:
    value = field.get_value(obj)
    if field.field_type in ("foreignkey", "onetoone"):
        if value is None:
            return ""
        target_admin = admin.get_model_admin(field.relation.target)
        return target_admin.get_field(field.relation.display_field).get_value(value)
    if field.field_type == "manytomany":
        if not value:
            return ""
        target_admin = admin.get_model_admin(field.relation.target)
        display_field = target_admin.get_field(field.relation.display_field)
        return ", ".join(str(display_field.get_value(item)) for item in value)
    return value


class Exporter:
    format: str
    content_type: str

    def file_extension(self) -> str:
        raise NotImplementedError

    def stream(
        self,
        admin: Admin,
        model_admin: ModelAdmin,
        objects: Iterable[Any],
        columns: list[str],
        header: list[str] | None = None,
    ) -> Iterator[bytes]:
        raise NotImplementedError


class CSVExporter(Exporter):
    format = "csv"
    content_type = "text/csv"

    def file_extension(self) -> str:
        return "csv"

    def stream(
        self,
        admin: Admin,
        model_admin: ModelAdmin,
        objects: Iterable[Any],
        columns: list[str],
        header: list[str] | None = None,
    ) -> Iterator[bytes]:
        fields = [model_admin.get_field(name) for name in columns]
        buffer = io.StringIO()
        writer = csv.writer(buffer)

        writer.writerow(header or [field.label for field in fields])
        yield buffer.getvalue().encode("utf-8")
        buffer.seek(0)
        buffer.truncate(0)

        for obj in objects:
            writer.writerow([cell_value(admin, field, obj) for field in fields])
            yield buffer.getvalue().encode("utf-8")
            buffer.seek(0)
            buffer.truncate(0)


class XLSXExporter(Exporter):
    format = "xlsx"
    content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    def file_extension(self) -> str:
        return "xlsx"

    def stream(
        self,
        admin: Admin,
        model_admin: ModelAdmin,
        objects: Iterable[Any],
        columns: list[str],
        header: list[str] | None = None,
    ) -> Iterator[bytes]:
        from openpyxl import Workbook

        fields = [model_admin.get_field(name) for name in columns]
        workbook = Workbook(write_only=True)
        sheet = workbook.create_sheet(model_admin.get_verbose_name())

        sheet.append(header or [field.label for field in fields])
        for obj in objects:
            row = [cell_value(admin, field, obj) for field in fields]
            # openpyxl accepts only str/int/float/bool/datetime cells.
            sheet.append(
                [
                    ""
                    if value is None
                    else value
                    if isinstance(value, (str, int, float, bool))
                    else str(value)
                    for value in row
                ]
            )

        buffer = io.BytesIO()
        workbook.save(buffer)
        yield buffer.getvalue()
