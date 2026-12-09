"""SQL-powered business analytics, joins, subqueries, views, and metadata service."""

from __future__ import annotations

from typing import Any

from employee_management.db import DatabaseConnection


class AnalyticsService:
    """Executes all 15 business analytics reports and SQL schema diagnostics in MySQL."""

    def __init__(self, db: DatabaseConnection) -> None:
        self._db = db

    # ------------------------------------------------------------------
    # Reports 1-3: Workforce Totals (ACTIVE vs INACTIVE)
    # ------------------------------------------------------------------
    def get_employee_status_counts(self) -> dict[str, int]:
        """Return total, active, and inactive employee counts via SQL aggregation."""
        sql = """
            SELECT
                COUNT(*) AS total_employees,
                COALESCE(SUM(CASE WHEN employment_status = 'ACTIVE' THEN 1 ELSE 0 END), 0) AS active_employees,
                COALESCE(SUM(CASE WHEN employment_status = 'INACTIVE' THEN 1 ELSE 0 END), 0) AS inactive_employees
            FROM employees
        """
        row = self._db.fetch_one(sql) or {}
        return {
            "total_employees": int(row.get("total_employees", 0)),
            "active_employees": int(row.get("active_employees", 0)),
            "inactive_employees": int(row.get("inactive_employees", 0)),
        }

    # ------------------------------------------------------------------
    # Reports 4 & 5: Department Headcount & Salary Summary (uses View + LEFT JOIN)
    # ------------------------------------------------------------------
    def get_department_summary(self) -> list[dict[str, Any]]:
        """Return department-wise headcount, average, min, max, and total salary."""
        sql = """
            SELECT
                department_id,
                department_name,
                location,
                employee_count,
                avg_salary,
                min_salary,
                max_salary,
                total_salary_expense
            FROM v_department_salary_summary
            ORDER BY employee_count DESC, department_id ASC
        """
        return self._db.fetch_all(sql)

    def get_departments_above_avg_headcount(self) -> list[dict[str, Any]]:
        """Subquery + HAVING: departments exceeding the average department headcount."""
        sql = """
            SELECT
                d.department_id,
                d.department_name,
                d.location,
                COUNT(e.employee_id) AS employee_count
            FROM departments d
            LEFT JOIN employees e ON d.department_id = e.department_id
            GROUP BY d.department_id, d.department_name, d.location
            HAVING COUNT(e.employee_id) > (
                SELECT AVG(dept_cnt)
                FROM (
                    SELECT COUNT(emp.employee_id) AS dept_cnt
                    FROM departments dept
                    LEFT JOIN employees emp ON dept.department_id = emp.department_id
                    GROUP BY dept.department_id
                ) AS counts_subquery
            )
            ORDER BY employee_count DESC
        """
        return self._db.fetch_all(sql)

    # ------------------------------------------------------------------
    # Reports 6-9 & 14: Salary Extremes, Company Avg, Total Expense, Top 5
    # ------------------------------------------------------------------
    def get_salary_analytics_overview(self) -> dict[str, Any]:
        """Return company average salary, total current expense, highest & lowest paid."""
        agg_sql = """
            SELECT
                COUNT(*) AS salaried_count,
                ROUND(COALESCE(AVG(salary_amount), 0), 2) AS company_avg_salary,
                ROUND(COALESCE(SUM(salary_amount), 0), 2) AS total_current_salary_expense,
                ROUND(COALESCE(MIN(salary_amount), 0), 2) AS min_salary,
                ROUND(COALESCE(MAX(salary_amount), 0), 2) AS max_salary
            FROM salary_history
            WHERE effective_to IS NULL
        """
        highest_sql = """
            SELECT e.employee_id, CONCAT(e.first_name, ' ', e.last_name) AS full_name,
                   d.department_name, e.job_title, sh.salary_amount
            FROM employees e
            INNER JOIN departments d ON e.department_id = d.department_id
            INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
            WHERE sh.salary_amount = (
                SELECT MAX(salary_amount) FROM salary_history WHERE effective_to IS NULL
            )
            ORDER BY e.employee_id ASC
        """
        lowest_sql = """
            SELECT e.employee_id, CONCAT(e.first_name, ' ', e.last_name) AS full_name,
                   d.department_name, e.job_title, sh.salary_amount
            FROM employees e
            INNER JOIN departments d ON e.department_id = d.department_id
            INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
            WHERE sh.salary_amount = (
                SELECT MIN(salary_amount) FROM salary_history WHERE effective_to IS NULL
            )
            ORDER BY e.employee_id ASC
        """
        return {
            "summary": self._db.fetch_one(agg_sql) or {},
            "highest_paid": self._db.fetch_all(highest_sql),
            "lowest_paid": self._db.fetch_all(lowest_sql),
        }

    def get_top_paid_employees(self, limit: int = 5) -> list[dict[str, Any]]:
        """Report 14: Top N highest-paid active/current employees ordered by salary DESC."""
        sql = """
            SELECT
                e.employee_id,
                CONCAT(e.first_name, ' ', e.last_name) AS full_name,
                d.department_name,
                e.job_title,
                sh.salary_amount
            FROM employees e
            INNER JOIN departments d ON e.department_id = d.department_id
            INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
            ORDER BY sh.salary_amount DESC, e.employee_id ASC
            LIMIT %s
        """
        return self._db.fetch_all(sql, (limit,))

    # ------------------------------------------------------------------
    # Reports 10 & 11: Subquery Salary Comparisons
    # ------------------------------------------------------------------
    def get_employees_above_company_average(self) -> list[dict[str, Any]]:
        """Report 10: Subquery finding employees earning more than company-wide average."""
        sql = """
            SELECT
                e.employee_id,
                CONCAT(e.first_name, ' ', e.last_name) AS full_name,
                d.department_name,
                e.job_title,
                sh.salary_amount
            FROM employees e
            INNER JOIN departments d ON e.department_id = d.department_id
            INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
            WHERE sh.salary_amount > (
                SELECT AVG(salary_amount) FROM salary_history WHERE effective_to IS NULL
            )
            ORDER BY sh.salary_amount DESC, e.employee_id ASC
        """
        return self._db.fetch_all(sql)

    def get_employees_above_department_average(self) -> list[dict[str, Any]]:
        """Report 11: Correlated subquery finding employees earning above their own department average."""
        sql = """
            SELECT
                e.employee_id,
                CONCAT(e.first_name, ' ', e.last_name) AS full_name,
                d.department_name,
                sh.salary_amount,
                (
                    SELECT ROUND(AVG(sh3.salary_amount), 2)
                    FROM employees e3
                    INNER JOIN salary_history sh3 ON e3.employee_id = sh3.employee_id AND sh3.effective_to IS NULL
                    WHERE e3.department_id = e.department_id
                ) AS department_avg_salary
            FROM employees e
            INNER JOIN departments d ON e.department_id = d.department_id
            INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
            WHERE sh.salary_amount > (
                SELECT AVG(sh2.salary_amount)
                FROM employees e2
                INNER JOIN salary_history sh2 ON e2.employee_id = sh2.employee_id AND sh2.effective_to IS NULL
                WHERE e2.department_id = e.department_id
            )
            ORDER BY d.department_name ASC, sh.salary_amount DESC
        """
        return self._db.fetch_all(sql)

    # ------------------------------------------------------------------
    # Reports 12, 13 & 15: Current-Year Hires, Job Title Breakdown, No Manager
    # ------------------------------------------------------------------
    def get_recent_hires_current_year(self) -> list[dict[str, Any]]:
        """Report 12: Employees hired during YEAR(CURDATE()) with tenure days."""
        sql = """
            SELECT
                e.employee_id,
                CONCAT(e.first_name, ' ', e.last_name) AS full_name,
                d.department_name,
                e.job_title,
                e.hire_date,
                DATEDIFF(CURDATE(), e.hire_date) AS days_since_hire
            FROM employees e
            INNER JOIN departments d ON e.department_id = d.department_id
            WHERE YEAR(e.hire_date) = YEAR(CURDATE())
            ORDER BY e.hire_date DESC, e.employee_id ASC
        """
        return self._db.fetch_all(sql)

    def get_employees_by_job_title(self) -> list[dict[str, Any]]:
        """Report 13: Employee count and average salary grouped by job_title."""
        sql = """
            SELECT
                e.job_title,
                COUNT(e.employee_id) AS employee_count,
                ROUND(COALESCE(AVG(sh.salary_amount), 0), 2) AS avg_salary
            FROM employees e
            LEFT JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
            GROUP BY e.job_title
            ORDER BY employee_count DESC, avg_salary DESC
        """
        return self._db.fetch_all(sql)

    def get_employees_without_manager(self) -> list[dict[str, Any]]:
        """Report 15: Employees where manager_id IS NULL."""
        sql = """
            SELECT
                e.employee_id,
                CONCAT(e.first_name, ' ', e.last_name) AS full_name,
                d.department_name,
                e.job_title,
                e.employment_status
            FROM employees e
            INNER JOIN departments d ON e.department_id = d.department_id
            WHERE e.manager_id IS NULL
            ORDER BY e.employee_id ASC
        """
        return self._db.fetch_all(sql)

    # ------------------------------------------------------------------
    # Additional SQL Skill Demonstrations (Joins, Location Subquery, DB Metadata)
    # ------------------------------------------------------------------
    def get_employees_with_departments_inner_join(self) -> list[dict[str, Any]]:
        """INNER JOIN demonstration: employees with their department names."""
        sql = """
            SELECT
                e.employee_id,
                CONCAT(e.first_name, ' ', e.last_name) AS full_name,
                d.department_name,
                d.location
            FROM employees e
            INNER JOIN departments d ON e.department_id = d.department_id
            ORDER BY e.employee_id ASC
        """
        return self._db.fetch_all(sql)

    def get_employees_with_managers_self_join(self) -> list[dict[str, Any]]:
        """SELF JOIN demonstration: employees matched with manager names."""
        sql = """
            SELECT
                e.employee_id,
                CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
                COALESCE(CONCAT(m.first_name, ' ', m.last_name), 'No Manager') AS manager_name
            FROM employees e
            LEFT JOIN employees m ON e.manager_id = m.employee_id
            ORDER BY e.employee_id ASC
        """
        return self._db.fetch_all(sql)

    def get_employees_by_department_location(self, location: str) -> list[dict[str, Any]]:
        """Subquery demonstration: employees working in departments at a given location."""
        sql = """
            SELECT employee_id, CONCAT(first_name, ' ', last_name) AS full_name, job_title, department_id
            FROM employees
            WHERE department_id IN (
                SELECT department_id FROM departments WHERE LOWER(location) = LOWER(%s)
            )
            ORDER BY employee_id ASC
        """
        return self._db.fetch_all(sql, (location.strip(),))

    def get_right_join_departments(self) -> list[dict[str, Any]]:
        """RIGHT JOIN demonstration: retains all departments even without employees."""
        sql = """
            SELECT
                d.department_id,
                d.department_name,
                e.employee_id,
                CONCAT(e.first_name, ' ', e.last_name) AS employee_name
            FROM employees e
            RIGHT JOIN departments d ON e.department_id = d.department_id
            ORDER BY d.department_id ASC, e.employee_id ASC
        """
        return self._db.fetch_all(sql)

    def list_database_tables(self) -> list[dict[str, Any]]:
        """Inspect base tables in current database using INFORMATION_SCHEMA."""
        sql = """
            SELECT TABLE_NAME AS table_name, ENGINE AS engine, TABLE_ROWS AS approx_rows
            FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME ASC
        """
        return self._db.fetch_all(sql)

    def list_database_views(self) -> list[dict[str, Any]]:
        """Inspect SQL views in current database using INFORMATION_SCHEMA.VIEWS."""
        sql = """
            SELECT TABLE_NAME AS view_name, IS_UPDATABLE AS is_updatable
            FROM INFORMATION_SCHEMA.VIEWS
            WHERE TABLE_SCHEMA = DATABASE()
            ORDER BY TABLE_NAME ASC
        """
        return self._db.fetch_all(sql)

    def list_database_indexes(self) -> list[dict[str, Any]]:
        """Inspect indexes across project tables via INFORMATION_SCHEMA.STATISTICS."""
        sql = """
            SELECT
                TABLE_NAME AS table_name,
                INDEX_NAME AS index_name,
                COLUMN_NAME AS column_name,
                NON_UNIQUE AS non_unique,
                SEQ_IN_INDEX AS seq_in_index
            FROM INFORMATION_SCHEMA.STATISTICS
            WHERE TABLE_SCHEMA = DATABASE()
            ORDER BY TABLE_NAME ASC, INDEX_NAME ASC, SEQ_IN_INDEX ASC
        """
        return self._db.fetch_all(sql)

    def show_table_indexes(self, table_name: str = "employees") -> list[dict[str, Any]]:
        """Run SHOW INDEX for an allowlisted core table."""
        allowed = {"departments", "employees", "salary_history"}
        if table_name not in allowed:
            raise ValueError(f"Unsupported table '{table_name}'. Choose from {sorted(allowed)}.")
        return self._db.fetch_all(f"SHOW INDEX FROM `{table_name}`")

    def explain_sample_query(self) -> list[dict[str, Any]]:
        """Run EXPLAIN on an indexed join query to demonstrate index execution planning."""
        sql = """
            EXPLAIN
            SELECT e.employee_id, e.first_name, sh.salary_amount
            FROM employees e
            INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
            WHERE e.department_id = 1 AND e.employment_status = 'ACTIVE'
        """
        return self._db.fetch_all(sql)
