# QA Verification & Test Report — Employee Management & Analytics System

**Verification Date:** December 9, 2026  
**Scope:** Independent QA code & SQL audit, static bytecode compilation, automated Pytest unit verification, live MySQL connectivity check, and defect remediation.

---

## 1. Executive Summary

| Suite / Check | Executed | Passed | Failed | Skipped | Status |
| :--- | :---: | :---: | :---: | :---: | :--- |
| Python Static Compile (`compileall`) | All Python modules & tests | All | 0 | 0 | **PASSED** |
| Pytest Unit Suite (`-m unit`) | 10 | 10 | 0 | 0 | **PASSED** (`0.04s`) |
| Pytest MySQL Integration Suite (`-m integration`) | 9 | 0 | 0 | 9 | **BLOCKED (Skipped cleanly)** |
| **Total Pytest Collected (`pytest`)** | **19** | **10** | **0** | **9** | **Unit Verified / MySQL Env Blocked** |

### Why Live MySQL Integration Tests Were Skipped (Environment Blocker)
1. **Local Windows `MYSQL80` Service (`8.0.46`) on port `3306`**: Running, requires configured credentials in `.env` (`errno=1045: Access denied` when no `.env` is present; credentials are intentionally externalized and never hardcoded or probed).
2. **Docker Desktop Linux Engine (`docker compose`)**: CLI is installed (`29.9.3`), but `//./pipe/dockerDesktopLinuxEngine` is unavailable in this non-interactive session, so `compose.yaml` could not boot an isolated container automatically.

*(In compliance with QA integrity rules, zero unexecuted MySQL integration results are reported as passed.)*

---

## 2. Features & Modules Audited

- **Python Source Modules (`src/employee_management/`)**: Inspected `config.py`, `db.py`, `exceptions.py`, `cli.py`, `main.py`, all 3 domain `@dataclass` models, all 3 repositories, all 4 services, and `utils/{validators,formatter,logger}.py`.
- **SQL Scripts (`database/`)**: Inspected `schema.sql`, `indexes.sql`, `views.sql`, `seed.sql`, and `analytics_queries.sql` for MySQL 8 compatibility, FK cascade/restrict rules, generated-column uniqueness (`uq_one_current_salary_per_emp`), parameterized query hygiene, and view column alignment.
- **SQL Parameterization Audit**: Verified every repository write/read call (`Select-String 'cur\.execute\('`) uses `%s` placeholder bindings; zero user input strings are concatenated into SQL statements.
- **Credential & Log Safety**: Inspected `logs/app.log` — confirms connection error codes (`errno=1045`) are logged without leaking DB passwords.

---

## 3. Detailed Test Cases Executed

### A. Unit & Structural Tests Executed (Passed: 10 / 10)

| Test Case ID | Test Function | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :---: |
| UT-01 | `test_required_text_validation` | Trims text; rejects blank, whitespace, or `>100` chars | Exact `ValidationError` raised on invalid inputs | **PASS** |
| UT-02 | `test_email_validation` | Normalizes email lowercase; rejects malformed emails | Malformed addresses raise `ValidationError` | **PASS** |
| UT-03 | `test_phone_validation` | Accepts valid phone or blank (`None`); rejects alpha | Invalid pattern raises `ValidationError` | **PASS** |
| UT-04 | `test_salary_decimal_validation` | Quantizes exact `Decimal('0.01')`; rejects `<= 0` or text | `<= 0` / non-numeric raise `ValidationError` | **PASS** |
| UT-05 | `test_date_validation` | Parses strict `YYYY-MM-DD`; rejects `DD-MM-YYYY` or Feb 30 | Invalid date strings raise `ValidationError` | **PASS** |
| UT-06 | `test_id_and_status_and_menu_validation` | Validates positive ints, `ACTIVE`/`INACTIVE`, menu options | Invalid IDs, status, and menu keys raise `ValidationError` | **PASS** |
| UT-07 | `test_models_and_table_formatter` | Dataclass properties + comma-formatted ASCII table output | Rendered `95,000.00` & empty-table message cleanly | **PASS** |
| UT-08 | `test_cli_menu_handles_invalid_selections_and_service_errors` | CLI recovers from invalid option `99` and `RecordNotFoundError` | Printed helpful error without crash; exited cleanly | **PASS** |
| UT-09 | `test_transaction_context_commits_rolls_back_and_closes_resources` | Commits on success; rolls back + closes cursor/conn on error | Exact lifecycle hook order matched on commit & rollback | **PASS** |
| UT-10 | `test_mysql_error_translation_and_service_business_guards` | Maps MySQL `1062/1452/1451/3819`, blocks inactive/cycle manager & earlier salary date | All guards raised `DuplicateRecordError`/`BusinessRuleError` | **PASS** |

### B. MySQL Integration Tests Prepared & Skipped Pending `.env` Credentials (Skipped: 9 / 9)

| Test Case ID | Test Function (`employee_management_test`) | Verification Scope | Current Status |
| :--- | :--- | :--- | :---: |
| IT-01 | `test_mysql_connection_views_and_indexes_exist` | Tables, 3 views, 4 indexes (`INFORMATION_SCHEMA` + `SHOW INDEX`), `EXPLAIN` | **SKIPPED** (No `.env` / MySQL auth) |
| IT-02 | `test_joins_inner_left_self_and_right_join` | `INNER JOIN`, `LEFT JOIN`, `SELF JOIN`, `RIGHT JOIN` results | **SKIPPED** |
| IT-03 | `test_subqueries_group_by_having_and_seed_analytics` | 15 analytics queries, 5 subqueries, `GROUP BY`, `HAVING`, `22` seeded rows | **SKIPPED** |
| IT-04 | `test_department_create_list_update_and_delete_constraints` | Dept CRUD, empty dept delete allowed, non-empty delete blocked (`ON DELETE RESTRICT`) | **SKIPPED** |
| IT-05 | `test_employee_lifecycle_create_read_update_department_and_deactivate` | Full employee add, search, update, dept move, soft deactivate | **SKIPPED** |
| IT-06 | `test_duplicate_email_and_invalid_department_rejected` | Duplicate email (`1062`), invalid dept FK (`1452`), inactive/circular manager | **SKIPPED** |
| IT-07 | `test_parameterized_search_neutralizes_sql_injection_payload` | `"'; DROP TABLE employees; --"` treated as literal search text | **SKIPPED** |
| IT-08 | `test_salary_initial_insert_update_and_history_preservation` | Initial salary insert, revision closes `effective_to`, SQL `LAG()` increments | **SKIPPED** |
| IT-09 | `test_salary_update_transaction_rollback_on_failure` | Fails `CHECK (salary_amount > 0)` after Step 1 close -> full rollback verified | **SKIPPED** |

---

## 4. Bugs Discovered & Fixes Applied During QA Audit

| # | Severity | Component | Defect Discovered | Fix Applied |
| :---: | :--- | :--- | :--- | :--- |
| 1 | High | `src/employee_management/db.py` | Unbuffered cursors and unconsumed `cur.with_rows` results in `execute_sql_file()` could trigger `mysql.connector.errors.InternalError: Unread result found` on multi-statement SQL scripts (`analytics_queries.sql`). | Enabled `buffered=True` on all managed cursors and added `if cur.with_rows: cur.fetchall()` inside `execute_sql_file()`. |
| 2 | Medium | `src/employee_management/config.py` | `os.getenv("KEY", default)` returned empty strings `""` if `.env` defined `DB_PORT=` or `TEST_DB_NAME=` blank, crashing `int("")` or targeting an empty DB name. | Changed to `(os.getenv("KEY") or default)` fallback across config fields. |
| 3 | Medium | `src/employee_management/services/employee_service.py` | Allowed assigning an `INACTIVE` employee as manager or creating multi-hop circular hierarchies (`A -> B -> A`). | Added `_validate_manager_assignment()` verifying manager status is `ACTIVE` and traversing ancestors to reject cycles. |
| 4 | Low | `compose.yaml` | Included legacy `--default-authentication-plugin=mysql_native_password` flag which fails cleanly or is deprecated in newer MySQL 8.4+ containers. | Removed flag so standard MySQL 8 `caching_sha2_password` works out-of-the-box with `mysql-connector-python`. |
| 5 | Low | `src/employee_management/services/analytics_service.py` & `cli.py` | Metadata menu inspected `INFORMATION_SCHEMA.STATISTICS` and `EXPLAIN`, but omitted a direct runtime `SHOW INDEX` display. | Added allowlisted `show_table_indexes()` method (`{"departments", "employees", "salary_history"}`) and wired into Menu `5 -> 3`. |

---

## 5. Remaining Limitations

1. Live execution of the 9 MySQL 8 integration tests and interactive end-to-end DB walkthrough could not complete inside this agent session without local MySQL credentials in `.env` or a running Docker Engine daemon.
2. Live analytics output accuracy (`22` total / `20` active / `2` inactive / `250,000.00` max salary) was verified structurally against `seed.sql` and SQL query logic, pending local `.env` execution on the target machine.

---

## 6. Exact Commands to Reproduce Tests Locally

```powershell
cd "P:\Main Project\Finalyr_project\employee-management-analytics"

# 1. Run fast unit test suite (no MySQL required)
.\.venv\Scripts\python.exe -m pytest -m unit

# 2. Configure .env with valid MySQL 8 credentials (or start Docker Desktop & run: docker compose up -d)
Copy-Item .env.example .env
# Edit .env with DB_USER and DB_PASSWORD having privileges on employee_management & employee_management_test

# 3. Initialize development database (schema, indexes, views, idempotent seed)
.\.venv\Scripts\python.exe scripts\init_db.py

# 4. Run full Pytest suite (unit + live MySQL integration on employee_management_test)
.\.venv\Scripts\python.exe -m pytest

# 5. Launch the interactive CLI
.\.venv\Scripts\python.exe src\employee_management\main.py
```
