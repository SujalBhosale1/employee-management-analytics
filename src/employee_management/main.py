"""Application entry point wiring configuration, MySQL connectivity, repositories, services, and CLI."""

from __future__ import annotations

import sys
from pathlib import Path

# Support running directly via `python src/employee_management/main.py` as well as `-m`
_SRC_DIR = str(Path(__file__).resolve().parents[1])
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from employee_management.cli import EmployeeManagementApp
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
from employee_management.utils.logger import setup_logger


def build_app(use_test_db: bool = False) -> EmployeeManagementApp:
    """Construct and wire all application dependencies cleanly."""
    config = AppConfig.load(use_test_db=use_test_db)
    logger = setup_logger(log_dir=config.log_dir, level=config.log_level)
    db = DatabaseConnection(config.db, logger=logger)

    dept_repo = DepartmentRepository(db)
    emp_repo = EmployeeRepository(db)
    sal_repo = SalaryRepository(db)

    dept_service = DepartmentService(dept_repo, logger=logger)
    emp_service = EmployeeService(emp_repo, dept_repo, logger=logger)
    sal_service = SalaryService(sal_repo, emp_repo, logger=logger)
    analytics_service = AnalyticsService(db)

    return EmployeeManagementApp(
        employee_service=emp_service,
        department_service=dept_service,
        salary_service=sal_service,
        analytics_service=analytics_service,
        logger=logger,
    )


def main() -> int:
    """Run the Employee Management & Analytics System CLI."""
    config = AppConfig.load()
    logger = setup_logger(log_dir=config.log_dir, level=config.log_level)
    db = DatabaseConnection(config.db, logger=logger)

    try:
        db.test_connection()
    except DatabaseError as exc:
        print(f"[STARTUP ERROR] {exc}")
        print("Hint: Ensure MySQL is running, .env is configured, and scripts/init_db.py has been executed.")
        return 1

    app = build_app()
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
