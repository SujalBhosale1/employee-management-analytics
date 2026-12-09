"""Salary history domain model using Decimal precision."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Mapping


@dataclass
class SalaryRecord:
    """Represents a historical or active compensation record for an employee."""

    employee_id: int
    salary_amount: Decimal
    effective_from: date
    effective_to: date | None = None
    salary_id: int | None = None
    created_at: datetime | None = None

    @property
    def is_current(self) -> bool:
        """Return True if this compensation record is currently active."""
        return self.effective_to is None

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> "SalaryRecord":
        """Construct a SalaryRecord instance from a MySQL dictionary row."""
        amount = row["salary_amount"]
        return cls(
            salary_id=row.get("salary_id"),
            employee_id=int(row["employee_id"]),
            salary_amount=amount if isinstance(amount, Decimal) else Decimal(str(amount)),
            effective_from=row["effective_from"],
            effective_to=row.get("effective_to"),
            created_at=row.get("created_at"),
        )
