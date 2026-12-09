"""Unit tests for input validation, models, and formatting helpers (no DB required)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from employee_management.cli import EmployeeManagementApp
from employee_management.config import DatabaseConfig
from employee_management.db import DatabaseConnection, translate_mysql_error
from employee_management.exceptions import (
    BusinessRuleError,
    DuplicateRecordError,
    RecordNotFoundError,
    ValidationError,
)
from employee_management.models import Department, Employee, SalaryRecord
from employee_management.services.employee_service import EmployeeService
from employee_management.services.salary_service import SalaryService
from mysql.connector import Error as MySQLError, errorcode
from employee_management.utils.formatter import render_table
from employee_management.utils.validators import (
    validate_date_input,
    validate_email,
    validate_menu_choice,
    validate_optional_positive_int,
    validate_phone,
    validate_positive_int,
    validate_required_text,
    validate_salary,
    validate_status,
)

pytestmark = pytest.mark.unit


def test_required_text_validation():
    assert validate_required_text("  Engineering  ", "Department name") == "Engineering"
    with pytest.raises(ValidationError):
        validate_required_text("", "First name")
    with pytest.raises(ValidationError):
        validate_required_text("   ", "First name")
    with pytest.raises(ValidationError):
        validate_required_text("x" * 101, "Department name", max_length=100)


def test_email_validation():
    assert validate_email("  Alice.Smith@Company.COM ") == "alice.smith@company.com"
    for bad_email in ("", "alice", "alice@", "@domain.com", "alice@domain"):
        with pytest.raises(ValidationError):
            validate_email(bad_email)


def test_phone_validation():
    assert validate_phone("+91-9820011001") == "+91-9820011001"
    assert validate_phone("   ") is None
    with pytest.raises(ValidationError):
        validate_phone("abc-123")


def test_salary_decimal_validation():
    assert validate_salary("85000.5") == Decimal("85000.50")
    assert validate_salary(120000) == Decimal("120000.00")
    for bad_salary in ("0", "-500", "abc", "", None):
        with pytest.raises(ValidationError):
            validate_salary(bad_salary)


def test_date_validation():
    assert validate_date_input("2025-04-15", "Hire date") == date(2025, 4, 15)
    assert validate_date_input(date(2024, 1, 1), "Hire date") == date(2024, 1, 1)
    for bad_date in ("", "15-04-2025", "2025/04/15", "2025-02-30", None):
        with pytest.raises(ValidationError):
            validate_date_input(bad_date, "Hire date")


def test_id_and_status_and_menu_validation():
    assert validate_positive_int("12", "Employee ID") == 12
    assert validate_optional_positive_int("", "Manager ID") is None
    assert validate_optional_positive_int("5", "Manager ID") == 5
    with pytest.raises(ValidationError):
        validate_positive_int(0, "Department ID")
    with pytest.raises(ValidationError):
        validate_positive_int("abc", "Department ID")

    assert validate_status("active") == "ACTIVE"
    with pytest.raises(ValidationError):
        validate_status("TERMINATED")

    assert validate_menu_choice(" 3 ", {"1", "2", "3"}) == "3"
    with pytest.raises(ValidationError):
        validate_menu_choice("9", {"1", "2", "3"})


def test_models_and_table_formatter():
    emp = Employee(
        employee_id=1,
        first_name="Asha",
        last_name="Rao",
        email="asha@example.com",
        job_title="Engineer",
        department_id=1,
        hire_date=date(2024, 1, 10),
    )
    dept = Department(department_id=1, department_name="Engineering", location="Bengaluru")
    sal = SalaryRecord(employee_id=1, salary_amount=Decimal("95000.00"), effective_from=date(2024, 1, 10))

    assert emp.full_name == "Asha Rao"
    assert dept.department_name == "Engineering"
    assert sal.is_current is True

    rendered = render_table([{"id": 1, "salary": Decimal("95000.00")}], [("id", "ID"), ("salary", "Salary")])
    assert "95,000.00" in rendered
    assert "No records found." in render_table([])


def test_cli_menu_handles_invalid_selections_and_service_errors():
    class _FakeEmpSvc:
        def get_employee_details(self, emp_id):
            raise RecordNotFoundError(f"Employee ID {emp_id} not found.")

    class _Dummy:
        pass

    inputs = iter(["99", "1", "3", "a", "999", "7", "6"])
    outputs: list[str] = []

    app = EmployeeManagementApp(
        employee_service=_FakeEmpSvc(),  # type: ignore[arg-type]
        department_service=_Dummy(),     # type: ignore[arg-type]
        salary_service=_Dummy(),         # type: ignore[arg-type]
        analytics_service=_Dummy(),      # type: ignore[arg-type]
        input_fn=lambda _: next(inputs),
        output_fn=outputs.append,
    )
    app.run()

    joined = "\n".join(outputs)
    assert "Invalid menu option" in joined
    assert "Employee ID 999 not found." in joined
    assert "Goodbye!" in joined


def test_transaction_context_commits_rolls_back_and_closes_resources(monkeypatch):
    events: list[str] = []

    class _FakeCursor:
        def execute(self, *args, **kwargs):
            events.append("execute")

        def close(self):
            events.append("cursor_close")

    class _FakeConn:
        def start_transaction(self):
            events.append("start_tx")

        def commit(self):
            events.append("commit")

        def rollback(self):
            events.append("rollback")

        def is_connected(self):
            return True

        def cursor(self, **kwargs):
            events.append("cursor_open")
            return _FakeCursor()

        def close(self):
            events.append("conn_close")

    db = DatabaseConnection(DatabaseConfig("127.0.0.1", 3306, "u", "p", "d"))
    monkeypatch.setattr(db, "connect", lambda include_database=True: _FakeConn())

    with db.transaction() as cur:
        cur.execute("SELECT 1")
    assert events == ["start_tx", "cursor_open", "execute", "commit", "cursor_close", "conn_close"]

    events.clear()
    with pytest.raises(RuntimeError):
        with db.transaction() as cur:
            cur.execute("UPDATE ...")
            raise RuntimeError("Simulated mid-transaction failure")
    assert events == ["start_tx", "cursor_open", "execute", "rollback", "cursor_close", "conn_close"]


def test_mysql_error_translation_and_service_business_guards():
    assert isinstance(translate_mysql_error(MySQLError(errno=errorcode.ER_DUP_ENTRY, msg="dup")), DuplicateRecordError)
    assert isinstance(translate_mysql_error(MySQLError(errno=errorcode.ER_NO_REFERENCED_ROW_2, msg="fk")), BusinessRuleError)
    assert isinstance(translate_mysql_error(MySQLError(errno=errorcode.ER_ROW_IS_REFERENCED_2, msg="ref")), BusinessRuleError)
    assert isinstance(translate_mysql_error(MySQLError(errno=3819, msg="check")), BusinessRuleError)

    class _FakeEmpRepo:
        def __init__(self, rows):
            self._rows = rows

        def get_by_id(self, emp_id):
            return self._rows.get(emp_id)

    class _FakeSalRepo:
        def get_current_salary(self, emp_id):
            return {"employee_id": emp_id, "effective_from": date(2025, 1, 1), "salary_amount": Decimal("90000.00")}

    emp_svc = EmployeeService(
        _FakeEmpRepo({
            1: {"employee_id": 1, "manager_id": None, "employment_status": "ACTIVE"},
            6: {"employee_id": 6, "manager_id": 1, "employment_status": "ACTIVE"},
            11: {"employee_id": 11, "manager_id": 6, "employment_status": "INACTIVE"},
        }),  # type: ignore[arg-type]
        object(),  # type: ignore[arg-type]
    )
    with pytest.raises(BusinessRuleError):
        emp_svc._validate_manager_assignment(11, employee_id=6)  # inactive manager
    with pytest.raises(BusinessRuleError):
        emp_svc._validate_manager_assignment(6, employee_id=1)   # cycle 1 -> 6 -> 1

    sal_svc = SalaryService(
        _FakeSalRepo(),  # type: ignore[arg-type]
        _FakeEmpRepo({1: {"employee_id": 1}}),  # type: ignore[arg-type]
    )
    with pytest.raises(BusinessRuleError):
        sal_svc.update_salary(1, "100000.00", "2024-12-31")  # earlier than current start date
