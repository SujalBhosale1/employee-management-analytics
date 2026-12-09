"""Business logic and validation layer for department operations."""

from __future__ import annotations

import logging
from typing import Any

from employee_management.exceptions import BusinessRuleError, RecordNotFoundError
from employee_management.repositories.department_repository import DepartmentRepository
from employee_management.utils.validators import (
    validate_positive_int,
    validate_required_text,
)


class DepartmentService:
    """Coordinates validation and repository calls for departments."""

    def __init__(self, repo: DepartmentRepository, logger: logging.Logger | None = None) -> None:
        self._repo = repo
        self._logger = logger or logging.getLogger(__name__)

    def add_department(self, department_name: str, location: str = "Headquarters") -> dict[str, Any]:
        """Validate inputs and create a new department."""
        clean_name = validate_required_text(department_name, "Department name", max_length=100)
        clean_location = validate_required_text(location or "Headquarters", "Location", max_length=100)
        dept_id = self._repo.create(clean_name, clean_location)
        self._logger.info("Created department id=%s name=%s", dept_id, clean_name)
        return self.get_department(dept_id)

    def get_department(self, department_id: int | str) -> dict[str, Any]:
        """Retrieve a department by ID or raise RecordNotFoundError."""
        dept_id = validate_positive_int(department_id, "Department ID")
        dept = self._repo.get_by_id(dept_id)
        if not dept:
            raise RecordNotFoundError(f"Department ID {dept_id} not found.")
        return dept

    def list_departments(self) -> list[dict[str, Any]]:
        """List all departments."""
        return self._repo.list_all()

    def update_department(
        self, department_id: int | str, department_name: str, location: str
    ) -> dict[str, Any]:
        """Validate inputs and update an existing department."""
        dept_id = validate_positive_int(department_id, "Department ID")
        self.get_department(dept_id)
        clean_name = validate_required_text(department_name, "Department name", max_length=100)
        clean_location = validate_required_text(location, "Location", max_length=100)
        self._repo.update(dept_id, clean_name, clean_location)
        self._logger.info("Updated department id=%s", dept_id)
        return self.get_department(dept_id)

    def delete_department(self, department_id: int | str) -> bool:
        """Delete an empty department; blocks removal if employees belong to it."""
        dept_id = validate_positive_int(department_id, "Department ID")
        self.get_department(dept_id)
        assigned_count = self._repo.count_employees(dept_id)
        if assigned_count > 0:
            raise BusinessRuleError(
                f"Cannot delete department {dept_id}: {assigned_count} employee(s) still assigned."
            )
        deleted = self._repo.delete(dept_id)
        if deleted:
            self._logger.info("Deleted empty department id=%s", dept_id)
        return deleted

    def list_department_employees(self, department_id: int | str) -> list[dict[str, Any]]:
        """Return employees belonging to a verified department."""
        dept_id = validate_positive_int(department_id, "Department ID")
        self.get_department(dept_id)
        return self._repo.list_employees(dept_id)

    def get_department_headcounts(self) -> list[dict[str, Any]]:
        """Return employee counts across all departments (including zero-employee departments)."""
        return self._repo.get_department_headcounts()
