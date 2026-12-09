"""Shared Pytest fixtures targeting dedicated employee_management_test database only."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Generator

import pytest

from employee_management.config import AppConfig
from employee_management.db import DatabaseConnection
from employee_management.exceptions import DatabaseError
from employee_management.repositories.department_repository import DepartmentRepository
from employee_management.repositories.employee_repository import EmployeeRepository
from employee_management.repositories.salary_repository import SalaryRepository
from employee_management.services.analytics_service import AnalyticsService
from employee_management.services.department_service import DepartmentService
from employee_management.services.employee_service import EmployeeService
from employee_management.services.salary_service import SalaryService


@pytest.fixture(scope="session")
def test_db() -> Generator[DatabaseConnection, None, None]:
    """Initialize employee_management_test schema, indexes, and views safely."""
    config = AppConfig.load(use_test_db=True)
    test_db_name = config.db.database
    if "test" not in test_db_name.lower():
        raise RuntimeError(f"Refusing to run integration tests against non-test database: {test_db_name}")

    logger = logging.getLogger("ema_tests")
    db = DatabaseConnection(config.db, logger=logger)
    sql_dir: Path = config.sql_dir

    try:
        db.execute_sql_file(sql_dir / "schema.sql", target_database=test_db_name)
        db.execute_sql_file(sql_dir / "indexes.sql", target_database=test_db_name, ignore_index_exists=True)
        db.execute_sql_file(sql_dir / "views.sql", target_database=test_db_name)
    except DatabaseError as exc:
        pytest.skip(f"MySQL integration server unavailable ({exc})")

    yield db


@pytest.fixture
def clean_test_db(test_db: DatabaseConnection) -> DatabaseConnection:
    """Truncate and re-seed employee_management_test before each integration test."""
    with test_db.transaction() as cur:
        cur.execute("SET FOREIGN_KEY_CHECKS = 0")
        cur.execute("TRUNCATE TABLE salary_history")
        cur.execute("TRUNCATE TABLE employees")
        cur.execute("TRUNCATE TABLE departments")
        cur.execute("SET FOREIGN_KEY_CHECKS = 1")

    sql_dir = AppConfig.load(use_test_db=True).sql_dir
    test_db.execute_sql_file(sql_dir / "seed.sql", target_database=test_db.database_name)
    return test_db


@pytest.fixture
def services(clean_test_db: DatabaseConnection) -> dict:
    """Wire fresh repository and service instances against clean_test_db."""
    dept_repo = DepartmentRepository(clean_test_db)
    emp_repo = EmployeeRepository(clean_test_db)
    sal_repo = SalaryRepository(clean_test_db)
    return {
        "db": clean_test_db,
        "dept_repo": dept_repo,
        "emp_repo": emp_repo,
        "sal_repo": sal_repo,
        "dept": DepartmentService(dept_repo),
        "emp": EmployeeService(emp_repo, dept_repo),
        "sal": SalaryService(sal_repo, emp_repo),
        "analytics": AnalyticsService(clean_test_db),
    }
