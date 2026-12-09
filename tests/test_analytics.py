"""MySQL integration tests verifying joins, subqueries, GROUP BY, HAVING, views, indexes, and analytics."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

pytestmark = pytest.mark.integration


def test_mysql_connection_views_and_indexes_exist(services):
    db = services["db"]
    analytics = services["analytics"]

    assert db.test_connection() is True

    tables = {row["table_name"] for row in analytics.list_database_tables()}
    assert {"departments", "employees", "salary_history"}.issubset(tables)

    views = {row["view_name"] for row in analytics.list_database_views()}
    assert {
        "v_employee_directory",
        "v_department_salary_summary",
        "v_active_employees",
    }.issubset(views)

    indexes = {row["index_name"] for row in analytics.list_database_indexes()}
    assert {
        "idx_employees_department_id",
        "idx_employees_employment_status",
        "idx_employees_hire_date",
        "idx_salary_history_emp_dates",
    }.issubset(indexes)

    explain_rows = analytics.explain_sample_query()
    assert len(explain_rows) >= 1

    show_idx_rows = analytics.show_table_indexes("employees")
    assert any(r["Key_name"] == "idx_employees_department_id" for r in show_idx_rows)


def test_joins_inner_left_self_and_right_join(services):
    analytics = services["analytics"]

    inner_rows = analytics.get_employees_with_departments_inner_join()
    assert len(inner_rows) == 22

    self_rows = analytics.get_employees_with_managers_self_join()
    aarav = next(r for r in self_rows if r["employee_name"] == "Aarav Sharma")
    ananya = next(r for r in self_rows if r["employee_name"] == "Ananya Verma")
    assert aarav["manager_name"] == "No Manager"
    assert ananya["manager_name"] == "Aarav Sharma"

    right_rows = analytics.get_right_join_departments()
    research_row = next(r for r in right_rows if r["department_name"] == "Research & Innovation")
    assert research_row["employee_id"] is None


def test_subqueries_group_by_having_and_seed_analytics(services):
    analytics = services["analytics"]

    counts = analytics.get_employee_status_counts()
    assert counts["total_employees"] == 22
    assert counts["active_employees"] == 20
    assert counts["inactive_employees"] == 2

    dept_summary = analytics.get_department_summary()
    assert len(dept_summary) == 6
    empty_dept = next(d for d in dept_summary if d["department_name"] == "Research & Innovation")
    assert empty_dept["employee_count"] == 0

    above_headcount = analytics.get_departments_above_avg_headcount()
    assert any(d["department_name"] == "Engineering" for d in above_headcount)

    sal_overview = analytics.get_salary_analytics_overview()
    assert sal_overview["highest_paid"][0]["full_name"] == "Aarav Sharma"
    assert sal_overview["highest_paid"][0]["salary_amount"] == Decimal("250000.00")
    assert sal_overview["lowest_paid"][0]["salary_amount"] == Decimal("64000.00")

    top5 = analytics.get_top_paid_employees(5)
    assert len(top5) == 5
    assert top5[0]["salary_amount"] >= top5[1]["salary_amount"]

    above_company_avg = analytics.get_employees_above_company_average()
    company_avg = Decimal(str(sal_overview["summary"]["company_avg_salary"]))
    assert all(Decimal(str(r["salary_amount"])) > company_avg for r in above_company_avg)

    above_dept_avg = analytics.get_employees_above_department_average()
    assert all(
        Decimal(str(r["salary_amount"])) > Decimal(str(r["department_avg_salary"]))
        for r in above_dept_avg
    )

    bengaluru_staff = analytics.get_employees_by_department_location("Bengaluru")
    assert len(bengaluru_staff) == 6

    recent_hires = analytics.get_recent_hires_current_year()
    assert all(r["hire_date"].year == date.today().year for r in recent_hires)
    assert len(recent_hires) == 4

    no_mgr = analytics.get_employees_without_manager()
    assert len(no_mgr) == 5

    job_groups = analytics.get_employees_by_job_title()
    assert len(job_groups) >= 10
