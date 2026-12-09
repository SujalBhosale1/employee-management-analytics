"""MySQL persistence operations for employee salary history with atomic transactions."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from employee_management.db import DatabaseConnection


class SalaryRepository:
    """Data-access layer for temporal salary_history records."""

    def __init__(self, db: DatabaseConnection) -> None:
        self._db = db

    def add_initial_salary(
        self,
        employee_id: int,
        salary_amount: Decimal,
        effective_from: date,
    ) -> int:
        """Insert the initial open salary record for an employee."""
        sql = """
            INSERT INTO salary_history (employee_id, salary_amount, effective_from, effective_to)
            VALUES (%s, %s, %s, NULL)
        """
        with self._db.transaction() as cur:
            cur.execute(sql, (employee_id, salary_amount, effective_from))
            return int(cur.lastrowid)

    def update_salary_atomic(
        self,
        employee_id: int,
        new_salary_amount: Decimal,
        effective_from: date,
    ) -> int:
        """Close previous open salary record and insert new record within ONE transaction."""
        close_sql = """
            UPDATE salary_history
            SET effective_to = %s
            WHERE employee_id = %s AND effective_to IS NULL
        """
        insert_sql = """
            INSERT INTO salary_history (employee_id, salary_amount, effective_from, effective_to)
            VALUES (%s, %s, %s, NULL)
        """
        with self._db.transaction() as cur:
            cur.execute(close_sql, (effective_from, employee_id))
            cur.execute(insert_sql, (employee_id, new_salary_amount, effective_from))
            return int(cur.lastrowid)

    def get_current_salary(self, employee_id: int) -> dict[str, Any] | None:
        """Fetch currently active salary record (effective_to IS NULL)."""
        sql = """
            SELECT
                sh.salary_id,
                sh.employee_id,
                CONCAT(e.first_name, ' ', e.last_name) AS full_name,
                sh.salary_amount,
                sh.effective_from,
                sh.effective_to
            FROM salary_history sh
            INNER JOIN employees e ON sh.employee_id = e.employee_id
            WHERE sh.employee_id = %s AND sh.effective_to IS NULL
        """
        return self._db.fetch_one(sql, (employee_id,))

    def get_salary_history(self, employee_id: int) -> list[dict[str, Any]]:
        """Return chronological salary history for an employee."""
        sql = """
            SELECT
                salary_id,
                employee_id,
                salary_amount,
                effective_from,
                effective_to,
                CASE WHEN effective_to IS NULL THEN 'CURRENT' ELSE 'HISTORICAL' END AS record_state
            FROM salary_history
            WHERE employee_id = %s
            ORDER BY effective_from ASC, salary_id ASC
        """
        return self._db.fetch_all(sql, (employee_id,))

    def get_increment_history(self, employee_id: int) -> list[dict[str, Any]]:
        """Compute increment amounts and percentages across salary revisions using SQL LAG()."""
        sql = """
            SELECT
                salary_id,
                employee_id,
                effective_from,
                salary_amount AS new_salary,
                LAG(salary_amount) OVER (ORDER BY effective_from ASC, salary_id ASC) AS previous_salary,
                salary_amount - LAG(salary_amount) OVER (ORDER BY effective_from ASC, salary_id ASC) AS increment_amount,
                ROUND(
                    ((salary_amount - LAG(salary_amount) OVER (ORDER BY effective_from ASC, salary_id ASC))
                    / NULLIF(LAG(salary_amount) OVER (ORDER BY effective_from ASC, salary_id ASC), 0)) * 100,
                    2
                ) AS increment_percent
            FROM salary_history
            WHERE employee_id = %s
            ORDER BY effective_from ASC, salary_id ASC
        """
        return self._db.fetch_all(sql, (employee_id,))

    def get_salary_statistics(self) -> dict[str, Any]:
        """Calculate company-wide current salary aggregates directly in MySQL."""
        sql = """
            SELECT
                COUNT(*) AS salaried_employees,
                ROUND(COALESCE(MIN(salary_amount), 0), 2) AS min_salary,
                ROUND(COALESCE(MAX(salary_amount), 0), 2) AS max_salary,
                ROUND(COALESCE(AVG(salary_amount), 0), 2) AS avg_salary,
                ROUND(COALESCE(SUM(salary_amount), 0), 2) AS total_salary_expense
            FROM salary_history
            WHERE effective_to IS NULL
        """
        return self._db.fetch_one(sql) or {}
