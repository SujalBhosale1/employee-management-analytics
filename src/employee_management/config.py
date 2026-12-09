"""Environment-driven application and MySQL configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE_PATH = PROJECT_ROOT / ".env"

if ENV_FILE_PATH.exists():
    load_dotenv(dotenv_path=ENV_FILE_PATH)
else:
    load_dotenv()


@dataclass(frozen=True)
class DatabaseConfig:
    """MySQL connection parameters loaded safely from environment variables."""

    host: str
    port: int
    user: str
    password: str
    database: str

    @classmethod
    def from_env(cls, use_test_db: bool = False) -> "DatabaseConfig":
        """Build configuration from .env or OS environment variables."""
        db_name = (
            (os.getenv("TEST_DB_NAME") or "employee_management_test")
            if use_test_db
            else (os.getenv("DB_NAME") or "employee_management")
        )
        return cls(
            host=os.getenv("DB_HOST") or "127.0.0.1",
            port=int(os.getenv("DB_PORT") or "3306"),
            user=os.getenv("DB_USER") or "ema_user",
            password=os.getenv("DB_PASSWORD", ""),
            database=db_name,
        )


@dataclass(frozen=True)
class AppConfig:
    """Top-level application settings."""

    db: DatabaseConfig
    log_level: str
    log_dir: Path
    sql_dir: Path

    @classmethod
    def load(cls, use_test_db: bool = False) -> "AppConfig":
        """Load runtime application paths and DB settings."""
        return cls(
            db=DatabaseConfig.from_env(use_test_db=use_test_db),
            log_level=(os.getenv("LOG_LEVEL") or "INFO").upper(),
            log_dir=PROJECT_ROOT / "logs",
            sql_dir=PROJECT_ROOT / "database",
        )
