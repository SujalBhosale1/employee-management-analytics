"""Input validation helpers for IDs, text fields, emails, dates, and Decimal salaries."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Iterable

from employee_management.exceptions import ValidationError

_EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_PHONE_REGEX = re.compile(r"^[+]?[\d\s\-()]{7,20}$")
ALLOWED_STATUSES = frozenset({"ACTIVE", "INACTIVE"})


def validate_required_text(value: str | None, field_name: str, max_length: int = 100) -> str:
    """Validate non-empty string input within max column length."""
    if value is None or not str(value).strip():
        raise ValidationError(f"{field_name} is required and cannot be empty.")
    cleaned = str(value).strip()
    if len(cleaned) > max_length:
        raise ValidationError(f"{field_name} cannot exceed {max_length} characters.")
    return cleaned


def validate_optional_text(value: str | None, field_name: str, max_length: int = 100) -> str | None:
    """Clean optional string text or return None when blank."""
    if value is None or not str(value).strip():
        return None
    cleaned = str(value).strip()
    if len(cleaned) > max_length:
        raise ValidationError(f"{field_name} cannot exceed {max_length} characters.")
    return cleaned


def validate_email(email: str | None) -> str:
    """Validate normalized email format."""
    cleaned = validate_required_text(email, "Email", max_length=150).lower()
    if not _EMAIL_REGEX.match(cleaned):
        raise ValidationError(f"Invalid email format: '{email}'. Expected example: user@company.com")
    return cleaned


def validate_phone(phone: str | None) -> str | None:
    """Validate optional contact number (7-20 digits/separators)."""
    cleaned = validate_optional_text(phone, "Phone", max_length=20)
    if cleaned is None:
        return None
    if not _PHONE_REGEX.match(cleaned):
        raise ValidationError("Phone must be 7-20 characters containing digits, spaces, '+', '-' or parentheses.")
    return cleaned


def validate_positive_int(value: int | str | None, field_name: str) -> int:
    """Validate positive integer identifiers."""
    if value is None or str(value).strip() == "":
        raise ValidationError(f"{field_name} is required.")
    try:
        parsed = int(str(value).strip())
    except ValueError as exc:
        raise ValidationError(f"{field_name} must be a valid integer.") from exc
    if parsed <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    return parsed


def validate_optional_positive_int(value: int | str | None, field_name: str) -> int | None:
    """Validate optional positive integer (returns None if blank)."""
    if value is None or str(value).strip() == "":
        return None
    return validate_positive_int(value, field_name)


def validate_date_input(value: date | str | None, field_name: str = "Date") -> date:
    """Parse and validate a YYYY-MM-DD date string or date object."""
    if value is None:
        raise ValidationError(f"{field_name} is required (YYYY-MM-DD).")
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    cleaned = str(value).strip()
    if not cleaned:
        raise ValidationError(f"{field_name} is required (YYYY-MM-DD).")
    try:
        return datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValidationError(f"Invalid {field_name}: '{value}'. Use YYYY-MM-DD format (e.g., 2025-04-01).") from exc


def validate_salary(amount: Decimal | int | float | str | None) -> Decimal:
    """Validate monetary salary using exact Decimal precision (> 0)."""
    if amount is None or str(amount).strip() == "":
        raise ValidationError("Salary amount is required.")
    try:
        dec_amount = Decimal(str(amount).strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError(f"Invalid salary amount: '{amount}'. Provide a numeric value.") from exc
    if dec_amount <= Decimal("0.00"):
        raise ValidationError("Salary amount must be greater than zero.")
    return dec_amount


def validate_status(status: str | None) -> str:
    """Validate employment status against allowed domain values."""
    cleaned = validate_required_text(status, "Employment status", max_length=20).upper()
    if cleaned not in ALLOWED_STATUSES:
        raise ValidationError(f"Invalid status '{status}'. Allowed: {', '.join(sorted(ALLOWED_STATUSES))}.")
    return cleaned


def validate_menu_choice(choice: str, valid_choices: Iterable[str]) -> str:
    """Validate interactive CLI menu choice."""
    valid_set = set(valid_choices)
    cleaned = choice.strip()
    if cleaned not in valid_set:
        raise ValidationError(f"Invalid menu option '{cleaned}'. Choose from: {', '.join(sorted(valid_set))}.")
    return cleaned
