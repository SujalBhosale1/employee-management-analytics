"""MySQL 8 database connectivity, connection lifecycle, and transaction manager."""

from __future__ import annotations

import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator, Sequence

import mysql.connector
from mysql.connector import Error as MySQLError
from mysql.connector import errorcode

from employee_management.config import DatabaseConfig
from employee_management.exceptions import (
    BusinessRuleError,
    DatabaseError,
    DuplicateRecordError,
)


def translate_mysql_error(exc: MySQLError, context: str = "Database operation") -> Exception:
    """Translate low-level MySQL errors into clear application-domain exceptions."""
    errno = getattr(exc, "errno", None)
    msg = str(exc)

    if errno == errorcode.ER_DUP_ENTRY:
        return DuplicateRecordError(f"{context} failed: duplicate unique value ({msg}).")
    if errno in (errorcode.ER_NO_REFERENCED_ROW_2, errorcode.ER_NO_REFERENCED_ROW):
        return BusinessRuleError(f"{context} failed: referenced department or employee ID does not exist.")
    if errno in (errorcode.ER_ROW_IS_REFERENCED_2, errorcode.ER_ROW_IS_REFERENCED):
        return BusinessRuleError(f"{context} blocked: dependent child records still reference this record.")
    if errno == 3819:  # MySQL 8 CHECK constraint violation
        return BusinessRuleError(f"{context} failed: value violates database check constraint ({msg}).")
    return DatabaseError(f"{context} failed due to MySQL error: {msg}")


class DatabaseConnection:
    """Encapsulates MySQL 8 connection management, safe cursor cleanup, and transactions."""

    def __init__(self, config: DatabaseConfig, logger: logging.Logger | None = None) -> None:
        self._config = config
        self._logger = logger or logging.getLogger(__name__)

    @property
    def database_name(self) -> str:
        """Expose configured database name (without exposing credentials)."""
        return self._config.database

    def connect(self, include_database: bool = True):
        """Open and return a MySQL connection."""
        kwargs: dict[str, Any] = {
            "host": self._config.host,
            "port": self._config.port,
            "user": self._config.user,
            "password": self._config.password,
            "autocommit": False,
        }
        if include_database:
            kwargs["database"] = self._config.database

        try:
            conn = mysql.connector.connect(**kwargs)
            return conn
        except MySQLError as exc:
            self._logger.error(
                "Failed to connect to MySQL host=%s port=%s db=%s (errno=%s)",
                self._config.host,
                self._config.port,
                self._config.database if include_database else "<server>",
                getattr(exc, "errno", "unknown"),
            )
            raise DatabaseError(
                f"Unable to connect to MySQL database '{self._config.database}' "
                f"on {self._config.host}:{self._config.port}. Verify MySQL is running and .env credentials."
            ) from exc

    def test_connection(self) -> bool:
        """Verify database reachability with a lightweight SELECT 1 probe."""
        with self.cursor() as cur:
            cur.execute("SELECT 1 AS ok")
            row = cur.fetchone()
            return bool(row and row.get("ok") == 1)

    @contextmanager
    def cursor(self, dictionary: bool = True) -> Generator[Any, None, None]:
        """Provide a safely managed buffered cursor and connection for read operations."""
        conn = None
        cur = None
        try:
            conn = self.connect(include_database=True)
            cur = conn.cursor(dictionary=dictionary, buffered=True)
            yield cur
        except MySQLError as exc:
            raise translate_mysql_error(exc) from exc
        finally:
            if cur is not None:
                cur.close()
            if conn is not None and conn.is_connected():
                conn.close()

    @contextmanager
    def transaction(self, dictionary: bool = True) -> Generator[Any, None, None]:
        """Provide an atomic transaction context committing on success or rolling back on error."""
        conn = None
        cur = None
        try:
            conn = self.connect(include_database=True)
            conn.start_transaction()
            cur = conn.cursor(dictionary=dictionary, buffered=True)
            yield cur
            conn.commit()
        except Exception as exc:
            if conn is not None and conn.is_connected():
                conn.rollback()
            if isinstance(exc, MySQLError):
                raise translate_mysql_error(exc) from exc
            raise
        finally:
            if cur is not None:
                cur.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def execute_sql_file(
        self,
        sql_path: Path,
        target_database: str | None = None,
        ignore_index_exists: bool = False,
    ) -> int:
        """Execute multi-statement SQL file safely (supports overriding target DB for testing)."""
        raw_sql = sql_path.read_text(encoding="utf-8")
        cleaned_lines = [
            line for line in raw_sql.splitlines() if not line.lstrip().startswith("--")
        ]
        sql_body = "\n".join(cleaned_lines)

        if target_database:
            sql_body = sql_body.replace(
                "CREATE DATABASE IF NOT EXISTS employee_management",
                f"CREATE DATABASE IF NOT EXISTS `{target_database}`",
            ).replace(
                "USE employee_management;",
                f"USE `{target_database}`;",
            )

        statements = [stmt.strip() for stmt in sql_body.split(";") if stmt.strip()]
        executed = 0

        conn = None
        cur = None
        try:
            conn = self.connect(include_database=False)
            cur = conn.cursor()
            if target_database:
                cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{target_database}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
                cur.execute(f"USE `{target_database}`")

            for stmt in statements:
                try:
                    cur.execute(stmt)
                    if cur.with_rows:
                        cur.fetchall()
                    executed += 1
                except MySQLError as exc:
                    # 1061 = ER_DUP_KEYNAME (index already exists on re-run)
                    if ignore_index_exists and getattr(exc, "errno", None) == 1061:
                        continue
                    raise translate_mysql_error(exc, context=f"Executing {sql_path.name}") from exc
            conn.commit()
            return executed
        finally:
            if cur is not None:
                cur.close()
            if conn is not None and conn.is_connected():
                conn.close()

    def fetch_all(self, query: str, params: Sequence[Any] | None = None) -> list[dict[str, Any]]:
        """Execute a parameterized SELECT query and return all dictionary rows."""
        with self.cursor(dictionary=True) as cur:
            cur.execute(query, params or ())
            return list(cur.fetchall())

    def fetch_one(self, query: str, params: Sequence[Any] | None = None) -> dict[str, Any] | None:
        """Execute a parameterized SELECT query and return a single dictionary row or None."""
        with self.cursor(dictionary=True) as cur:
            cur.execute(query, params or ())
            return cur.fetchone()
