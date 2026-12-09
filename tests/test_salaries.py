"""MySQL integration tests for Salary History, Increments, and Transaction Rollback."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from employee_management.exceptions import BusinessRuleError

pytestmark = pytest.mark.integration


def test_salary_initial_insert_update_and_history_preservation(services):
    emp_svc = services["emp"]
    sal_svc = services["sal"]

    new_emp = emp_svc.add_employee(
        first_name="Nandini",
        last_name="Rao",
        email="nandini.rao@novatech.example",
        job_title="Analyst",
        department_id=2,
        hire_date="2024-01-01",
    )
    emp_id = new_emp["employee_id"]

    # Add initial salary
    s1 = sal_svc.add_initial_salary(emp_id, Decimal("80000.00"), "2024-01-01")
    assert s1["salary_amount"] == Decimal("80000.00")
    assert s1["effective_to"] is None

    # Duplicate initial salary rejected
    with pytest.raises(BusinessRuleError):
        sal_svc.add_initial_salary(emp_id, "85000.00", "2024-06-01")

    # Atomic salary revision closes previous record and opens new one
    s2 = sal_svc.update_salary(emp_id, Decimal("96000.00"), "2025-01-01")
    assert s2["salary_amount"] == Decimal("96000.00")

    history = sal_svc.get_salary_history(emp_id)
    assert len(history) == 2
    assert history[0]["salary_amount"] == Decimal("80000.00")
    assert history[0]["effective_to"] == date(2025, 1, 1)
    assert history[0]["record_state"] == "HISTORICAL"
    assert history[1]["salary_amount"] == Decimal("96000.00")
    assert history[1]["effective_to"] is None
    assert history[1]["record_state"] == "CURRENT"

    increments = sal_svc.get_increment_history(emp_id)
    assert increments[1]["increment_amount"] == Decimal("16000.00")
    assert increments[1]["increment_percent"] == Decimal("20.00")


def test_salary_update_transaction_rollback_on_failure(services):
    """Force failure inside Step 2 of atomic update and prove Step 1 is rolled back."""
    sal_repo = services["sal_repo"]
    sal_svc = services["sal"]

    before_current = sal_svc.get_current_salary(7)
    before_history_count = len(sal_svc.get_salary_history(7))

    # Passing negative DECIMAL violates MySQL CHECK (salary_amount > 0) AFTER closing the open row
    with pytest.raises(BusinessRuleError):
        sal_repo.update_salary_atomic(
            employee_id=7,
            new_salary_amount=Decimal("-1000.00"),
            effective_from=date(2025, 5, 1),
        )

    after_current = sal_svc.get_current_salary(7)
    after_history_count = len(sal_svc.get_salary_history(7))

    assert after_current["salary_id"] == before_current["salary_id"]
    assert after_current["salary_amount"] == before_current["salary_amount"]
    assert after_current["effective_to"] is None
    assert after_history_count == before_history_count
