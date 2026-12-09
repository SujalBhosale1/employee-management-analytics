"""Domain data models for departments, employees, and salary history."""

from employee_management.models.department import Department
from employee_management.models.employee import Employee
from employee_management.models.salary import SalaryRecord

__all__ = ["Department", "Employee", "SalaryRecord"]
