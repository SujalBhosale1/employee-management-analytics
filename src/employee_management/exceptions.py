"""Custom exception hierarchy for clear domain and database error reporting."""


class EmployeeManagementError(Exception):
    """Base exception for all application-level errors."""


class ValidationError(EmployeeManagementError):
    """Raised when input values fail format or range validation."""


class DuplicateRecordError(EmployeeManagementError):
    """Raised when attempting to insert a unique field that already exists."""


class RecordNotFoundError(EmployeeManagementError):
    """Raised when a requested department, employee, or salary record does not exist."""


class BusinessRuleError(EmployeeManagementError):
    """Raised when a business rule or foreign-key policy blocks an action."""


class DatabaseError(EmployeeManagementError):
    """Raised when MySQL connectivity or SQL execution fails."""
