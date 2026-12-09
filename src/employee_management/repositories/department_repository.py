"""MySQL persistence operations for departments."""

from __future__ import annotations

from typing import Any

from employee_management.db import DatabaseConnection


class DepartmentRepository:
    """Data-access layer for the departments table using parameterized SQL."""

    def __init__(self, db: DatabaseConnection) -> None:
        self._db = db

    def create(self, department_name: str, location: str) -> int:
        """Insert a new department record and return its generated ID."""
        sql = """
            INSERT INTO departments (department_name, location)
            VALUES (%s, %s)
        """
        with self._db.transaction() as cur:
            cur.execute(sql, (department_name, location))
            return int(cur.lastrowid)

    def get_by_id(self, department_id: int) -> dict[str, Any] | None:
        """Fetch a single department by primary key."""
        sql = """
            SELECT department_id, department_name, location, created_at
            FROM departments
            WHERE department_id = %s
        """
        return self._db.fetch_one(sql, (department_id,))

    def list_all(self) -> list[dict[str, Any]]:
        """Return all departments ordered by department_id."""
        sql = """
            SELECT department_id, department_name, location, created_at
            FROM departments
            ORDER BY department_id ASC
        """
        return self._db.fetch_all(sql)

    def update(self, department_id: int, department_name: str, location: str) -> bool:
        """Update department name and location."""
        sql = """
            UPDATE departments
            SET department_name = %s, location = %s
            WHERE department_id = %s
        """
        with self._db.transaction() as cur:
            cur.execute(sql, (department_name, location, department_id))
            return cur.rowcount > 0

    def delete(self, department_id: int) -> bool:
        """Delete an empty department; blocked by ON DELETE RESTRICT if employees exist."""
        sql = "DELETE FROM departments WHERE department_id = %s"
        with self._db.transaction() as cur:
            cur.execute(sql, (department_id,))
            return cur.rowcount > 0

    def count_employees(self, department_id: int) -> int:
        """Return total employees assigned to a department."""
        sql = "SELECT COUNT(*) AS emp_count FROM employees WHERE department_id = %s"
        row = self._db.fetch_one(sql, (department_id,))
        return int(row["emp_count"]) if row else 0

    def list_employees(self, department_id: int) -> list[dict[str, Any]]:
        """List employees belonging to the given department."""
        sql = """
            SELECT
                employee_id,
                full_name,
                email,
                job_title,
                manager_name,
                hire_date,
                employment_status,
                current_salary
            FROM v_employee_directory
            WHERE department_id = %s
            ORDER BY employee_id ASC
        """
        return self._db.fetch_all(sql, (department_id,))

    def get_department_headcounts(self) -> list[dict[str, Any]]:
        """Return employee counts for every department using LEFT JOIN (includes empty departments)."""
        sql = """
            SELECT
                d.department_id,
                d.department_name,
                d.location,
                COUNT(e.employee_id) AS employee_count
            FROM departments d
            LEFT JOIN employees e ON d.department_id = e.department_id
            GROUP BY d.department_id, d.department_name, d.location
            ORDER BY employee_count DESC, d.department_id ASC
        """
        return self._db.fetch_all(sql)
