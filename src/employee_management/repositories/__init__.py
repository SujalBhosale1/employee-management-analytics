"""Repository package exports."""

from employee_management.repositories.department_repository import DepartmentRepository
from employee_management.repositories.employee_repository import EmployeeRepository
from employee_management.repositories.salary_repository import SalaryRepository

__all__ = ["DepartmentRepository", "EmployeeRepository", "SalaryRepository"]
