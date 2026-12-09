"""MySQL persistence operations for employees."""

from __future__ import annotations

from typing import Any

from employee_management.db import DatabaseConnection
from employee_management.models.employee import Employee


class EmployeeRepository:
    """Data-access layer for the employees table and directory views."""

    def __init__(self, db: DatabaseConnection) -> None:
        self._db = db

    def create(self, emp: Employee) -> int:
        """Insert a new employee row and return generated employee_id."""
        sql = """
            INSERT INTO employees (
                first_name, last_name, email, phone, job_title,
                department_id, manager_id, hire_date, employment_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        params = (
            emp.first_name,
            emp.last_name,
            emp.email,
            emp.phone,
            emp.job_title,
            emp.department_id,
            emp.manager_id,
            emp.hire_date,
            emp.employment_status,
        )
        with self._db.transaction() as cur:
            cur.execute(sql, params)
            return int(cur.lastrowid)

    def get_by_id(self, employee_id: int) -> dict[str, Any] | None:
        """Fetch raw employee row by employee_id."""
        sql = """
            SELECT
                employee_id, first_name, last_name, email, phone, job_title,
                department_id, manager_id, hire_date, employment_status,
                created_at, updated_at
            FROM employees
            WHERE employee_id = %s
        """
        return self._db.fetch_one(sql, (employee_id,))

    def get_detailed_by_id(self, employee_id: int) -> dict[str, Any] | None:
        """Fetch full employee profile including department, manager, and current salary view."""
        sql = """
            SELECT *
            FROM v_employee_directory
            WHERE employee_id = %s
        """
        return self._db.fetch_one(sql, (employee_id,))

    def list_all(self, active_only: bool = False) -> list[dict[str, Any]]:
        """List employees using v_active_employees or v_employee_directory."""
        if active_only:
            sql = "SELECT * FROM v_active_employees ORDER BY employee_id ASC"
        else:
            sql = "SELECT * FROM v_employee_directory ORDER BY employee_id ASC"
        return self._db.fetch_all(sql)

    def search_by_name(self, name_pattern: str) -> list[dict[str, Any]]:
        """Case-insensitive partial name search using LIKE and CONCAT."""
        like_value = f"%{name_pattern.strip()}%"
        sql = """
            SELECT *
            FROM v_employee_directory
            WHERE LOWER(full_name) LIKE LOWER(%s)
            ORDER BY employee_id ASC
        """
        return self._db.fetch_all(sql, (like_value,))

    def search_by_department(self, department_id: int) -> list[dict[str, Any]]:
        """List all employees assigned to a specific department ID."""
        sql = """
            SELECT *
            FROM v_employee_directory
            WHERE department_id = %s
            ORDER BY employee_id ASC
        """
        return self._db.fetch_all(sql, (department_id,))

    def update_details(
        self,
        employee_id: int,
        first_name: str,
        last_name: str,
        email: str,
        phone: str | None,
        job_title: str,
        manager_id: int | None,
    ) -> bool:
        """Update editable employee profile attributes."""
        sql = """
            UPDATE employees
            SET first_name = %s,
                last_name = %s,
                email = %s,
                phone = %s,
                job_title = %s,
                manager_id = %s
            WHERE employee_id = %s
        """
        with self._db.transaction() as cur:
            cur.execute(
                sql,
                (first_name, last_name, email, phone, job_title, manager_id, employee_id),
            )
            return cur.rowcount > 0

    def change_department(self, employee_id: int, department_id: int) -> bool:
        """Transfer an employee to a different department."""
        sql = """
            UPDATE employees
            SET department_id = %s
            WHERE employee_id = %s
        """
        with self._db.transaction() as cur:
            cur.execute(sql, (department_id, employee_id))
            return cur.rowcount > 0

    def deactivate(self, employee_id: int) -> bool:
        """Soft-deactivate an employee instead of deleting historical records."""
        sql = """
            UPDATE employees
            SET employment_status = 'INACTIVE'
            WHERE employee_id = %s
        """
        with self._db.transaction() as cur:
            cur.execute(sql, (employee_id,))
            return cur.rowcount > 0
