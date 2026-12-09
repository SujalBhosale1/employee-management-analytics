"""Business logic and atomic transaction coordination for salary history."""

from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal
from typing import Any

from employee_management.exceptions import BusinessRuleError, RecordNotFoundError
from employee_management.repositories.employee_repository import EmployeeRepository
from employee_management.repositories.salary_repository import SalaryRepository
from employee_management.utils.validators import (
    validate_date_input,
    validate_positive_int,
    validate_salary,
)


class SalaryService:
    """Enforces salary history preservation, non-overlapping periods, and Decimal math."""

    def __init__(
        self,
        salary_repo: SalaryRepository,
        employee_repo: EmployeeRepository,
        logger: logging.Logger | None = None,
    ) -> None:
        self._salary_repo = salary_repo
        self._emp_repo = employee_repo
        self._logger = logger or logging.getLogger(__name__)

    def add_initial_salary(
        self,
        employee_id: int | str,
        salary_amount: Decimal | int | float | str,
        effective_from: date | str,
    ) -> dict[str, Any]:
        """Add initial open salary record for an employee who does not yet have one."""
        emp_id = validate_positive_int(employee_id, "Employee ID")
        amount = validate_salary(salary_amount)
        start_date = validate_date_input(effective_from, "Effective start date")

        if self._emp_repo.get_by_id(emp_id) is None:
            raise RecordNotFoundError(f"Employee ID {emp_id} not found.")

        existing_current = self._salary_repo.get_current_salary(emp_id)
        if existing_current is not None:
            raise BusinessRuleError(
                f"Employee ID {emp_id} already has an active salary record. "
                "Use Update Salary to revise compensation while preserving history."
            )

        existing_history = self._salary_repo.get_salary_history(emp_id)
        if existing_history:
            latest_end = max(
                (r["effective_to"] or r["effective_from"] for r in existing_history)
            )
            if start_date < latest_end:
                raise BusinessRuleError(
                    f"Effective date {start_date} overlaps prior salary history ending {latest_end}."
                )

        salary_id = self._salary_repo.add_initial_salary(emp_id, amount, start_date)
        self._logger.info("Added initial salary id=%s emp_id=%s amount=%s", salary_id, emp_id, amount)
        return self.get_current_salary(emp_id)

    def update_salary(
        self,
        employee_id: int | str,
        new_salary_amount: Decimal | int | float | str,
        effective_from: date | str,
    ) -> dict[str, Any]:
        """Close current salary and insert revised salary inside an atomic transaction."""
        emp_id = validate_positive_int(employee_id, "Employee ID")
        amount = validate_salary(new_salary_amount)
        new_start = validate_date_input(effective_from, "New effective date")

        if self._emp_repo.get_by_id(emp_id) is None:
            raise RecordNotFoundError(f"Employee ID {emp_id} not found.")

        current = self._salary_repo.get_current_salary(emp_id)
        if current is None:
            raise BusinessRuleError(
                f"Employee ID {emp_id} has no active salary record. Add an initial salary first."
            )

        prev_start = current["effective_from"]
        if new_start <= prev_start:
            raise BusinessRuleError(
                f"New effective date ({new_start}) must be strictly later than "
                f"the current salary start date ({prev_start}) to avoid overlapping periods."
            )

        new_salary_id = self._salary_repo.update_salary_atomic(emp_id, amount, new_start)
        self._logger.info(
            "Updated salary atomically new_salary_id=%s emp_id=%s amount=%s",
            new_salary_id,
            emp_id,
            amount,
        )
        return self.get_current_salary(emp_id)

    def get_current_salary(self, employee_id: int | str) -> dict[str, Any]:
        """Return current salary for an employee or raise RecordNotFoundError."""
        emp_id = validate_positive_int(employee_id, "Employee ID")
        if self._emp_repo.get_by_id(emp_id) is None:
            raise RecordNotFoundError(f"Employee ID {emp_id} not found.")
        row = self._salary_repo.get_current_salary(emp_id)
        if row is None:
            raise RecordNotFoundError(f"No active salary record found for Employee ID {emp_id}.")
        return row

    def get_salary_history(self, employee_id: int | str) -> list[dict[str, Any]]:
        """Return full compensation history for an employee."""
        emp_id = validate_positive_int(employee_id, "Employee ID")
        if self._emp_repo.get_by_id(emp_id) is None:
            raise RecordNotFoundError(f"Employee ID {emp_id} not found.")
        return self._salary_repo.get_salary_history(emp_id)

    def get_increment_history(self, employee_id: int | str) -> list[dict[str, Any]]:
        """Return revision-by-revision increment amounts and percentages."""
        emp_id = validate_positive_int(employee_id, "Employee ID")
        if self._emp_repo.get_by_id(emp_id) is None:
            raise RecordNotFoundError(f"Employee ID {emp_id} not found.")
        return self._salary_repo.get_increment_history(emp_id)

    def get_salary_statistics(self) -> dict[str, Any]:
        """Return SQL-computed salary summary across current employees."""
        return self._salary_repo.get_salary_statistics()
