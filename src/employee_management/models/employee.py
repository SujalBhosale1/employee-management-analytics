"""Employee domain model."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Mapping


@dataclass
class Employee:
    """Represents an employee master record."""

    first_name: str
    last_name: str
    email: str
    job_title: str
    department_id: int
    hire_date: date
    phone: str | None = None
    manager_id: int | None = None
    employment_status: str = "ACTIVE"
    employee_id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @property
    def full_name(self) -> str:
        """Return employee full display name."""
        return f"{self.first_name} {self.last_name}"

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> "Employee":
        """Construct an Employee instance from a MySQL dictionary row."""
        return cls(
            employee_id=row.get("employee_id"),
            first_name=row["first_name"],
            last_name=row["last_name"],
            email=row["email"],
            phone=row.get("phone"),
            job_title=row["job_title"],
            department_id=int(row["department_id"]),
            manager_id=int(row["manager_id"]) if row.get("manager_id") is not None else None,
            hire_date=row["hire_date"],
            employment_status=row.get("employment_status", "ACTIVE"),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at"),
        )
