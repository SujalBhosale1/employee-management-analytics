"""Business logic and validation layer for employee management."""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

from employee_management.exceptions import BusinessRuleError, RecordNotFoundError
from employee_management.models.employee import Employee
from employee_management.repositories.department_repository import DepartmentRepository
from employee_management.repositories.employee_repository import EmployeeRepository
from employee_management.utils.validators import (
    validate_date_input,
    validate_email,
    validate_optional_positive_int,
    validate_phone,
    validate_positive_int,
    validate_required_text,
    validate_status,
)


class EmployeeService:
    """Coordinates validation, business rules, and MySQL persistence for employees."""

    def __init__(
        self,
        employee_repo: EmployeeRepository,
        department_repo: DepartmentRepository,
        logger: logging.Logger | None = None,
    ) -> None:
        self._emp_repo = employee_repo
        self._dept_repo = department_repo
        self._logger = logger or logging.getLogger(__name__)

    def _validate_manager_assignment(self, manager_id: int | None, employee_id: int | None = None) -> None:
        """Ensure manager exists, is ACTIVE, and creates no cyclic reporting chain."""
        if manager_id is None:
            return
        if employee_id is not None and manager_id == employee_id:
            raise BusinessRuleError("An employee cannot be assigned as their own manager.")

        mgr = self._emp_repo.get_by_id(manager_id)
        if mgr is None:
            raise BusinessRuleError(f"Invalid manager ID {manager_id}: manager employee does not exist.")
        if mgr.get("employment_status") != "ACTIVE":
            raise BusinessRuleError(f"Manager ID {manager_id} is INACTIVE and cannot supervise employees.")

        # Walk up the supervision chain to reject circular hierarchies (A -> B -> A)
        if employee_id is not None:
            visited: set[int] = {employee_id}
            cursor_id: int | None = manager_id
            while cursor_id is not None:
                if cursor_id in visited:
                    raise BusinessRuleError("Circular manager hierarchy detected; assignment rejected.")
                visited.add(cursor_id)
                ancestor = self._emp_repo.get_by_id(cursor_id)
                cursor_id = int(ancestor["manager_id"]) if ancestor and ancestor.get("manager_id") is not None else None

    def add_employee(
        self,
        first_name: str,
        last_name: str,
        email: str,
        job_title: str,
        department_id: int | str,
        hire_date: date | str,
        phone: str | None = None,
        manager_id: int | str | None = None,
        employment_status: str = "ACTIVE",
    ) -> dict[str, Any]:
        """Validate all employee fields and persist a new employee record."""
        clean_first = validate_required_text(first_name, "First name", max_length=50)
        clean_last = validate_required_text(last_name, "Last name", max_length=50)
        clean_email = validate_email(email)
        clean_phone = validate_phone(phone)
        clean_title = validate_required_text(job_title, "Job title", max_length=100)
        dept_id = validate_positive_int(department_id, "Department ID")
        mgr_id = validate_optional_positive_int(manager_id, "Manager ID")
        parsed_hire_date = validate_date_input(hire_date, "Hire date")
        clean_status = validate_status(employment_status)

        if self._dept_repo.get_by_id(dept_id) is None:
            raise BusinessRuleError(f"Invalid department ID {dept_id}: department does not exist.")
        self._validate_manager_assignment(mgr_id)

        employee = Employee(
            first_name=clean_first,
            last_name=clean_last,
            email=clean_email,
            phone=clean_phone,
            job_title=clean_title,
            department_id=dept_id,
            manager_id=mgr_id,
            hire_date=parsed_hire_date,
            employment_status=clean_status,
        )
        new_id = self._emp_repo.create(employee)
        self._logger.info("Added employee id=%s dept_id=%s", new_id, dept_id)
        return self.get_employee_details(new_id)

    def list_employees(self, active_only: bool = False) -> list[dict[str, Any]]:
        """Display all employees (or active-only via v_active_employees)."""
        return self._emp_repo.list_all(active_only=active_only)

    def get_employee(self, employee_id: int | str) -> dict[str, Any]:
        """Return base employee record or raise RecordNotFoundError."""
        emp_id = validate_positive_int(employee_id, "Employee ID")
        emp = self._emp_repo.get_by_id(emp_id)
        if not emp:
            raise RecordNotFoundError(f"Employee ID {emp_id} not found.")
        return emp

    def get_employee_details(self, employee_id: int | str) -> dict[str, Any]:
        """Return detailed employee directory entry with department, manager, and salary."""
        emp_id = validate_positive_int(employee_id, "Employee ID")
        details = self._emp_repo.get_detailed_by_id(emp_id)
        if not details:
            raise RecordNotFoundError(f"Employee ID {emp_id} not found.")
        return details

    def search_by_name(self, name_query: str) -> list[dict[str, Any]]:
        """Search employees using a partial case-insensitive name match."""
        clean_query = validate_required_text(name_query, "Name query", max_length=100)
        return self._emp_repo.search_by_name(clean_query)

    def search_by_department(self, department_id: int | str) -> list[dict[str, Any]]:
        """Return employees belonging to a department ID."""
        dept_id = validate_positive_int(department_id, "Department ID")
        if self._dept_repo.get_by_id(dept_id) is None:
            raise RecordNotFoundError(f"Department ID {dept_id} not found.")
        return self._emp_repo.search_by_department(dept_id)

    def update_employee(
        self,
        employee_id: int | str,
        first_name: str,
        last_name: str,
        email: str,
        job_title: str,
        phone: str | None = None,
        manager_id: int | str | None = None,
    ) -> dict[str, Any]:
        """Validate and update an employee's profile details."""
        emp_id = validate_positive_int(employee_id, "Employee ID")
        self.get_employee(emp_id)

        clean_first = validate_required_text(first_name, "First name", max_length=50)
        clean_last = validate_required_text(last_name, "Last name", max_length=50)
        clean_email = validate_email(email)
        clean_phone = validate_phone(phone)
        clean_title = validate_required_text(job_title, "Job title", max_length=100)
        mgr_id = validate_optional_positive_int(manager_id, "Manager ID")

        self._validate_manager_assignment(mgr_id, employee_id=emp_id)

        self._emp_repo.update_details(
            emp_id, clean_first, clean_last, clean_email, clean_phone, clean_title, mgr_id
        )
        self._logger.info("Updated details for employee id=%s", emp_id)
        return self.get_employee_details(emp_id)

    def change_department(self, employee_id: int | str, new_department_id: int | str) -> dict[str, Any]:
        """Transfer an employee to another valid department."""
        emp_id = validate_positive_int(employee_id, "Employee ID")
        dept_id = validate_positive_int(new_department_id, "Department ID")
        self.get_employee(emp_id)
        if self._dept_repo.get_by_id(dept_id) is None:
            raise BusinessRuleError(f"Invalid department ID {dept_id}: department does not exist.")

        self._emp_repo.change_department(emp_id, dept_id)
        self._logger.info("Changed department for employee id=%s to dept_id=%s", emp_id, dept_id)
        return self.get_employee_details(emp_id)

    def deactivate_employee(self, employee_id: int | str) -> dict[str, Any]:
        """Soft-deactivate an employee (never hard-deletes historical rows)."""
        emp_id = validate_positive_int(employee_id, "Employee ID")
        existing = self.get_employee(emp_id)
        if existing["employment_status"] == "INACTIVE":
            raise BusinessRuleError(f"Employee ID {emp_id} is already INACTIVE.")

        self._emp_repo.deactivate(emp_id)
        self._logger.info("Deactivated employee id=%s", emp_id)
        return self.get_employee_details(emp_id)
