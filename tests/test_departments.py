"""MySQL integration tests for Department CRUD and foreign key protection."""

from __future__ import annotations

import pytest

from employee_management.exceptions import BusinessRuleError, DuplicateRecordError

pytestmark = pytest.mark.integration


def test_department_create_list_update_and_delete_constraints(services):
    dept_svc = services["dept"]

    # Seeded empty department (#6 Research & Innovation) confirms LEFT JOIN behavior
    counts = dept_svc.get_department_headcounts()
    empty_dept = next(d for d in counts if d["department_name"] == "Research & Innovation")
    assert empty_dept["employee_count"] == 0

    # Create new department
    created = dept_svc.add_department("Cyber Security", "Noida")
    new_id = created["department_id"]
    assert created["department_name"] == "Cyber Security"

    # Duplicate department name blocked
    with pytest.raises(DuplicateRecordError):
        dept_svc.add_department("Engineering", "Mumbai")

    # Update department
    updated = dept_svc.update_department(new_id, "Information Security", "Gurugram")
    assert updated["department_name"] == "Information Security"
    assert updated["location"] == "Gurugram"

    # List employees in department 1 (Engineering)
    eng_emps = dept_svc.list_department_employees(1)
    assert len(eng_emps) >= 5

    # Cannot delete a department that has employees assigned
    with pytest.raises(BusinessRuleError):
        dept_svc.delete_department(1)

    # Can safely delete empty department
    assert dept_svc.delete_department(new_id) is True
