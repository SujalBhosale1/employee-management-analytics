"""Idempotent database initialization script (schema, indexes, views, optional seed)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from employee_management.config import AppConfig
from employee_management.db import DatabaseConnection
from employee_management.utils.logger import setup_logger


def initialize_database(use_test_db: bool = False, seed: bool = True) -> None:
    """Create database, tables, indexes, views, and optional sample seed data safely."""
    config = AppConfig.load(use_test_db=use_test_db)
    logger = setup_logger(log_dir=config.log_dir, level=config.log_level)
    db = DatabaseConnection(config.db, logger=logger)
    target_db = config.db.database
    sql_dir = config.sql_dir

    print(f"Initializing MySQL database '{target_db}' on {config.db.host}:{config.db.port}...")
    db.execute_sql_file(sql_dir / "schema.sql", target_database=target_db)
    print("  [OK] Applied schema.sql")

    db.execute_sql_file(
        sql_dir / "indexes.sql",
        target_database=target_db,
        ignore_index_exists=True,
    )
    print("  [OK] Applied indexes.sql")

    db.execute_sql_file(sql_dir / "views.sql", target_database=target_db)
    print("  [OK] Applied views.sql")

    if seed:
        db.execute_sql_file(sql_dir / "seed.sql", target_database=target_db)
        print("  [OK] Applied seed.sql (idempotent)")

    print("Database initialization complete.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize MySQL database schema, indexes, views, and seed data.")
    parser.add_argument("--no-seed", action="store_true", help="Skip loading sample seed data.")
    parser.add_argument("--test-db", action="store_true", help="Initialize TEST_DB_NAME instead of DB_NAME.")
    args = parser.parse_args()

    try:
        initialize_database(use_test_db=args.test_db, seed=not args.no_seed)
        return 0
    except Exception as exc:
        print(f"[INIT ERROR] {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
