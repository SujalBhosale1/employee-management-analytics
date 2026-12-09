"""Department domain model."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping


@dataclass
class Department:
    """Represents an organizational department."""

    department_name: str
    location: str = "Headquarters"
    department_id: int | None = None
    created_at: datetime | None = None

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> "Department":
        """Construct a Department instance from a MySQL dictionary row."""
        return cls(
            department_id=row.get("department_id"),
            department_name=row["department_name"],
            location=row.get("location") or "Headquarters",
            created_at=row.get("created_at"),
        )
