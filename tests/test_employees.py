"""MySQL integration tests for Employee CRUD, validation rules, and SQL injection safety."""

from __future__ import annotations

import pytest

from employee_management.exceptions import BusinessRuleError, DuplicateRecordError, RecordNotFoundError

pytestmark = pytest.mark.integration


def test_employee_lifecycle_create_read_update_department_and_deactivate(services):
    emp_svc = services["emp"]

    # Create
    created = emp_svc.add_employee(
        first_name="Raghav",
        last_name="Kulkarni",
        email="raghav.k@novatech.example",
        job_title="Platform Engineer",
        department_id=1,
        hire_date="2025-01-15",
        phone="+91-9800011223",
        manager_id=1,
    )
    emp_id = created["employee_id"]
    assert created["full_name"] == "Raghav Kulkarni"
    assert created["department_name"] == "Engineering"
    assert created["manager_name"] == "Aarav Sharma"
    assert created["employment_status"] == "ACTIVE"

    # Search by name and department
    by_name = emp_svc.search_by_name("Raghav")
    assert any(r["employee_id"] == emp_id for r in by_name)
    by_dept = emp_svc.search_by_department(1)
    assert any(r["employee_id"] == emp_id for r in by_dept)

    # Update details
    updated = emp_svc.update_employee(
        employee_id=emp_id,
        first_name="Raghav",
        last_name="Kulkarni",
        email="raghav.kulkarni@novatech.example",
        job_title="Senior Platform Engineer",
        phone="+91-9800011224",
        manager_id=2,
    )
    assert updated["job_title"] == "Senior Platform Engineer"
    assert updated["manager_name"] == "Priya Deshmukh"

    # Change department
    transferred = emp_svc.change_department(emp_id, 2)
    assert transferred["department_id"] == 2
    assert transferred["department_name"] == "Data Analytics"

    # Soft deactivation (preserves row instead of permanent deletion)
    deactivated = emp_svc.deactivate_employee(emp_id)
    assert deactivated["employment_status"] == "INACTIVE"
    assert emp_svc.get_employee(emp_id)["employee_id"] == emp_id


def test_duplicate_email_and_invalid_department_rejected(services):
    emp_svc = services["emp"]

    with pytest.raises(DuplicateRecordError):
        emp_svc.add_employee(
            first_name="Clone",
            last_name="User",
            email="aarav.sharma@novatech.example",
            job_title="Engineer",
            department_id=1,
            hire_date="2025-02-01",
        )

    with pytest.raises(BusinessRuleError):
        emp_svc.add_employee(
            first_name="Invalid",
            last_name="Dept",
            email="valid.new@novatech.example",
            job_title="Engineer",
            department_id=9999,
            hire_date="2025-02-01",
        )

    with pytest.raises(RecordNotFoundError):
        emp_svc.get_employee_details(99999)

    # Inactive manager (id=11) and circular reporting (1 -> 6 -> 1) must be rejected
    with pytest.raises(BusinessRuleError):
        emp_svc.add_employee(
            first_name="Report",
            last_name="ToInactive",
            email="inactive.mgr@novatech.example",
            job_title="Engineer",
            department_id=1,
            hire_date="2025-02-01",
            manager_id=11,
        )

    with pytest.raises(BusinessRuleError):
        emp_svc.update_employee(
            employee_id=1,
            first_name="Aarav",
            last_name="Sharma",
            email="aarav.sharma@novatech.example",
            job_title="VP of Engineering",
            manager_id=6,
        )


def test_parameterized_search_neutralizes_sql_injection_payload(services):
    emp_svc = services["emp"]
    before_count = len(emp_svc.list_employees())

    malicious_payload = "'; DROP TABLE employees; --"
    results = emp_svc.search_by_name(malicious_payload)

    assert results == []
    after_count = len(emp_svc.list_employees())
    assert after_count == before_count
