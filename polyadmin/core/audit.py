from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol, runtime_checkable

AUDIT_CREATE = "create"
AUDIT_UPDATE = "update"
AUDIT_DELETE = "delete"


@dataclass
class AuditEntry:
    # Values, not references: an entry outlives its request and may be serialised.
    # Set by the framework so entries from several processes agree on "now".
    at: datetime
    action: str
    # The label is captured at write time because the record may be gone when the log is read.
    resource: str
    object_pk: Any = None
    object_label: str = ""
    principal: Any = None


@runtime_checkable
class AuditLogger(Protocol):
    def record(self, entry: AuditEntry) -> None:
        ...


@runtime_checkable
class AuditReader(Protocol):
    def history(self, resource: str, pk: Any, limit: int) -> list[AuditEntry]:
        ...
