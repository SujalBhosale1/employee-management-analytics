"""Terminal formatting helpers using clean aligned ASCII tables."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Mapping, Sequence


def format_value(value: Any) -> str:
    """Convert Python/MySQL scalar types into clean display strings."""
    if value is None:
        return "-"
    if isinstance(value, Decimal):
        return f"{value:,.2f}"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    return str(value)


def render_table(
    rows: Sequence[Mapping[str, Any]],
    columns: Sequence[tuple[str, str]] | None = None,
    empty_message: str = "No records found.",
) -> str:
    """Format SQL query rows as an aligned ASCII table."""
    if not rows:
        return f"  {empty_message}"

    if columns is None:
        first_keys = list(rows[0].keys())
        columns = [(k, k.replace("_", " ").title()) for k in first_keys]

    widths: list[int] = []
    for key, header in columns:
        cell_max = max((len(format_value(r.get(key))) for r in rows), default=0)
        widths.append(max(len(header), cell_max))

    separator = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header_line = "| " + " | ".join(h.ljust(w) for (_, h), w in zip(columns, widths)) + " |"

    lines = [separator, header_line, separator]
    for row in rows:
        formatted_cells = [format_value(row.get(key)).ljust(w) for (key, _), w in zip(columns, widths)]
        lines.append("| " + " | ".join(formatted_cells) + " |")
    lines.append(separator)
    return "\n".join(lines)
