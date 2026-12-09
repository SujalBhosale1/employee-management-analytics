# Employee Management & Analytics System (Python + MySQL 8)

## 1. Project Title
**Employee Management & Analytics System** — Relational Workforce, Compensation History, and SQL Analytics Platform built with Python 3.12 and MySQL 8.0.

---

## 2. Project Overview
The **Employee Management & Analytics System** is a menu-driven backend CLI application engineered to manage organizational departments, employee master records, temporal salary history, and SQL-powered workforce analytics. Rather than treating the database as simple file storage, core business integrity—foreign keys, self-referencing manager hierarchies, `DECIMAL(12,2)` currency storage, database-level single-active-salary constraints, atomic transactions, views, and indexes—runs inside **MySQL 8.0**.

---

## 3. Problem Statement
Spreadsheets and flat-file trackers break down quickly when tracking organizational changes:
- Departments get deleted accidentally while employees are still assigned.
- Overwriting an employee's salary erases historical increment and audit records.
- Partial updates leave inconsistent records if an operation fails midway.
- Calculating payroll totals or departmental benchmarks manually in application code duplicates work that relational SQL engines execute reliably and accurately.

---

## 4. Objectives
1. Design a normalized **3NF MySQL 8.0 relational schema** (`departments`, `employees`, `salary_history`) with explicit `CHECK` and foreign-key constraints.
2. Implement clean layered Python OOP architecture (`models` → `repositories` → `services` → `cli`).
3. Enforce atomic **ACID database transactions** when updating salary revisions.
4. Implement **15 business analytics queries**, **3 SQL views**, **4 targeted indexes**, **5 join types**, and **5 subquery patterns** in ANSI/MySQL SQL.
5. Verify both input validation and MySQL integration rules automatically using **Pytest** against a dedicated `employee_management_test` database.

---

## 5. Technologies Used
- **Language:** Python 3.10+ (tested on Python 3.12.10)
- **Database:** MySQL 8.0
- **DB Driver:** `mysql-connector-python`
- **Configuration:** `python-dotenv` (`.env` isolated outside source code)
- **Testing:** `pytest` (unit + MySQL integration suites)
- **Containerization:** Docker & Docker Compose (`compose.yaml`)

---

## 6. Features
- **Employee Management:** Add, list full directory (with department, manager, and current salary), search (ID, partial name, department), update profile, transfer departments, and soft-deactivate (`ACTIVE` / `INACTIVE`) without permanent deletion.
- **Department Management:** Create, list headcounts (including empty departments via `LEFT JOIN`), inspect department staff, update details, and delete *only* when zero employees belong to the department.
- **Salary History Management:** Add initial salary, atomically update salary (closes previous row's `effective_to` and inserts the new open row in one transaction), inspect full timeline, compute increment amounts/`%` via SQL `LAG()`, and view payroll statistics using `DECIMAL(12,2)`.
- **15 SQL Analytics & Reports:** Headcounts (total/active/inactive), department salary comparison, highest/lowest paid, company average & total expense, above-company-average earners, above-department-average earners, current-year hires, job-title breakdown, top 5 earners, and unassigned-manager lookup.
- **Database Inspection:** Built-in menu displaying base tables, SQL views, `INFORMATION_SCHEMA` indexes, and live `EXPLAIN` execution plans.

---

## 7. System Architecture
```text
CLI Menu Layer (cli.py / EmployeeManagementApp)
        │  input/menu validation & ASCII table rendering
        ▼
Service Layer (EmployeeService, DepartmentService, SalaryService, AnalyticsService)
        │  business rules, date overlap checks, error translation
        ▼
Repository Layer (EmployeeRepository, DepartmentRepository, SalaryRepository)
        │  100% parameterized SQL (%s placeholders), view reads, analytics SQL
        ▼
Database Layer (db.py / DatabaseConnection)
        │  safe connect/close, transaction commit/rollback context manager
        ▼
MySQL 8.0 Engine (departments, employees, salary_history, Views, Indexes)
```

---

## 8. Project Folder Structure
```text
employee-management-analytics/
├── src/
│   └── employee_management/
│       ├── __init__.py
│       ├── main.py
│       ├── cli.py
│       ├── config.py
│       ├── db.py
│       ├── exceptions.py
│       ├── models/
│       │   ├── department.py
│       │   ├── employee.py
│       │   └── salary.py
│       ├── repositories/
│       │   ├── department_repository.py
│       │   ├── employee_repository.py
│       │   └── salary_repository.py
│       ├── services/
│       │   ├── analytics_service.py
│       │   ├── department_service.py
│       │   ├── employee_service.py
│       │   └── salary_service.py
│       └── utils/
│           ├── formatter.py
│           ├── logger.py
│           └── validators.py
├── database/
│   ├── schema.sql
│   ├── indexes.sql
│   ├── views.sql
│   ├── seed.sql
│   └── analytics_queries.sql
├── scripts/
│   └── init_db.py
├── tests/
│   ├── conftest.py
│   ├── test_validators.py
│   ├── test_employees.py
│   ├── test_departments.py
│   ├── test_salaries.py
│   └── test_analytics.py
├── logs/
│   └── .gitkeep
├── .env.example
├── .gitignore
├── compose.yaml
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## 9. Database Schema Explanation
1. **`departments`**: Stores unique `department_name` (`UNIQUE`), `location`, and `created_at`. Prevents duplicate department names.
2. **`employees`**: Stores employee identity, unique `email`, `job_title`, `department_id` (`NOT NULL`), nullable self-referencing `manager_id`, `hire_date`, and constrained `employment_status IN ('ACTIVE', 'INACTIVE')`.
   - `fk_employees_department`: `ON DELETE RESTRICT ON UPDATE CASCADE` — prevents deleting any department with employees assigned and rejects invalid department IDs.
   - `fk_employees_manager`: `ON DELETE SET NULL ON UPDATE CASCADE` — preserves employee rows cleanly if a manager reference is cleared.
3. **`salary_history`**: Stores exact `DECIMAL(12,2)` compensation with `effective_from`, nullable `effective_to`, `CHECK (salary_amount > 0)`, `CHECK (effective_to IS NULL OR effective_to > effective_from)`, and a generated column unique key `uq_one_current_salary_per_emp (employee_id, is_current)` guaranteeing at most one open salary record per employee.

---

## 10. Entity Relationship Explanation
- **`departments` (1) ──< `employees` (N)**: Every employee must belong to exactly one valid department (`department_id`). A department can have zero (`Research & Innovation`) or many employees.
- **`employees` (1) ──< `employees` (N)** *(Self-Referencing Hierarchy)*: An employee's `manager_id` references `employees.employee_id`. Department heads have `manager_id IS NULL`.
- **`employees` (1) ──< `salary_history` (N)**: One employee can accumulate multiple chronological salary rows over time (`effective_to IS NOT NULL`), while at most one row remains open (`effective_to IS NULL`).

---

## 11. SQL Concepts Demonstrated
- **SELECT & Operators:** `DISTINCT`, `WHERE`, `AND`, `OR`, `NOT`, `IN`, `BETWEEN`, `LIKE`, `IS NULL`, `ORDER BY`, `LIMIT`.
- **Functions:** Aggregates (`COUNT`, `SUM`, `AVG`, `MIN`, `MAX`), Strings (`CONCAT`, `UPPER`, `LOWER`, `LENGTH`), Dates (`CURDATE`, `YEAR`, `MONTH`, `DATEDIFF`), Window (`LAG`).
- **Clauses:** `WHERE` pre-aggregation filtering vs. `HAVING` post-`GROUP BY` filtering.
- **5 Join Types:**
  1. `INNER JOIN` (`employees` + `departments`)
  2. `LEFT JOIN` (`departments` + `employees`, retaining zero-employee departments)
  3. `SELF JOIN` (`employees e` + `employees m` for manager lookup)
  4. Multi-table `JOIN` (`employees` + `departments` + open `salary_history`)
  5. `RIGHT JOIN` (`employees` `RIGHT JOIN departments`, preserving all master departments)
- **5 Subqueries:** Above company average salary, maximum salary lookup, departments exceeding average headcount, location `IN (...)` filter, and correlated department-average comparison.
- **Views (`database/views.sql`):**
  - `v_employee_directory`: Master employee + department + manager + current salary view.
  - `v_department_salary_summary`: Department-wise headcount and min/max/avg/total salary aggregates.
  - `v_active_employees`: Active-status workforce filter.
- **Indexes (`database/indexes.sql`):**
  - `idx_employees_department_id`, `idx_employees_employment_status`, `idx_employees_hire_date`, `idx_salary_history_emp_dates`.
  - Indexes accelerate `WHERE`, `JOIN`, and `GROUP BY` lookups by avoiding full table scans, at a trade-off of extra disk space and slightly higher `INSERT`/`UPDATE`/`DELETE` overhead to keep B-trees updated.

### Sample Interview SQL Queries (with Explanations)
1. **Above Department Average (Correlated Subquery):**
   ```sql
   SELECT e.employee_id, CONCAT(e.first_name, ' ', e.last_name) AS full_name, sh.salary_amount
   FROM employees e
   INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
   WHERE sh.salary_amount > (
       SELECT AVG(sh2.salary_amount)
       FROM employees e2
       INNER JOIN salary_history sh2 ON e2.employee_id = sh2.employee_id AND sh2.effective_to IS NULL
       WHERE e2.department_id = e.department_id
   );
   ```
   *Why it works:* For each employee `e`, the inner subquery calculates the average active salary specifically where `e2.department_id = e.department_id`.
2. **Department Headcount Including Empty Departments (`LEFT JOIN` + `GROUP BY`):**
   ```sql
   SELECT d.department_name, COUNT(e.employee_id) AS employee_count
   FROM departments d
   LEFT JOIN employees e ON d.department_id = e.department_id
   GROUP BY d.department_id, d.department_name;
   ```
   *Why it works:* `COUNT(e.employee_id)` ignores `NULL` rows produced for empty departments like `Research & Innovation`, returning `0` accurately instead of `1` (`COUNT(*)`).

---

## 12. Python Concepts Demonstrated
- **OOP & Encapsulation:** `DatabaseConnection`, `DepartmentRepository`, `EmployeeRepository`, `SalaryRepository`, `DepartmentService`, `EmployeeService`, `SalaryService`, `AnalyticsService`, `EmployeeManagementApp`, and `@dataclass` domain models.
- **Context Managers (`@contextmanager`):** Guaranteed cursor/connection closure and automatic `commit()` / `rollback()` on transactions.
- **Security:** 100% parameterized SQL queries (`cur.execute(sql, params)`) preventing SQL injection.
- **Validation & Type Precision:** Regex email/phone checks, strict `YYYY-MM-DD` date parsing, and `decimal.Decimal` monetary handling (never floating-point).
- **Exception Handling & Logging:** Domain-specific exceptions (`ValidationError`, `DuplicateRecordError`, `BusinessRuleError`, `RecordNotFoundError`, `DatabaseError`) and credential-safe logging to `logs/app.log`.

---

## 13. Installation Instructions
```powershell
cd "P:\Main Project\Finalyr_project\employee-management-analytics"
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
```

---

## 14. MySQL Configuration (Docker or Local MySQL 8)
- **Option A — Docker Compose (`compose.yaml`):** Uses persistent named volume `mysql_ema_data`, creates `employee_management` and a non-root user configured via `.env`, and auto-loads SQL initialization scripts on fresh startup.
- **Option B — Local MySQL 8 Service (`MYSQL80`):** Create the non-root app user and grant access to both `employee_management` and `employee_management_test`:
  ```sql
  CREATE DATABASE IF NOT EXISTS employee_management;
  CREATE DATABASE IF NOT EXISTS employee_management_test;
  CREATE USER IF NOT EXISTS 'ema_user'@'localhost' IDENTIFIED BY 'YOUR_STRONG_PASSWORD';
  CREATE USER IF NOT EXISTS 'ema_user'@'127.0.0.1' IDENTIFIED BY 'YOUR_STRONG_PASSWORD';
  GRANT ALL PRIVILEGES ON employee_management.* TO 'ema_user'@'localhost';
  GRANT ALL PRIVILEGES ON employee_management.* TO 'ema_user'@'127.0.0.1';
  GRANT ALL PRIVILEGES ON employee_management_test.* TO 'ema_user'@'localhost';
  GRANT ALL PRIVILEGES ON employee_management_test.* TO 'ema_user'@'127.0.0.1';
  FLUSH PRIVILEGES;
  ```

---

## 15. Environment Variable Setup
```powershell
Copy-Item .env.example .env
# Edit .env and set DB_USER, DB_PASSWORD, MYSQL_ROOT_PASSWORD, MYSQL_PASSWORD
```

---

## 16. Database Initialization
```powershell
# Start MySQL with Docker (if using Docker)
docker compose up -d

# Initialize or re-apply schema, indexes, views, and idempotent seed data
.\.venv\Scripts\python.exe scripts\init_db.py
```

---

## 17. How to Run the Application
```powershell
.\.venv\Scripts\python.exe src\employee_management\main.py
```

---

## 18. How to Run Tests
```powershell
# Unit tests only (fast, no MySQL required)
.\.venv\Scripts\python.exe -m pytest -m unit

# Full test suite (unit + MySQL integration against employee_management_test)
.\.venv\Scripts\python.exe -m pytest
```
*Shut down Docker MySQL safely without deleting the volume:*
```powershell
docker compose down
```

---

## 19. Example Menu Output
```text
====================================================================
   EMPLOYEE MANAGEMENT & ANALYTICS SYSTEM (Python + MySQL 8)
====================================================================

MAIN MENU
  1. Employee Management
  2. Department Management
  3. Salary Management
  4. Analytics & Reports
  5. Database Information
  6. Exit
```

---

## 20. Example SQL Analytics Results
After seeding (`database/seed.sql` — 6 departments, 22 employees, 28 salary records):
- Total employees: `22` (`20` ACTIVE, `2` INACTIVE)
- Empty department (`Research & Innovation`): `0` employees preserved via `LEFT JOIN`
- Employees without manager (`manager_id IS NULL`): `5` department leads
- Highest-paid employee: `Aarav Sharma` (`250,000.00` in Engineering)
- Lowest-paid employee: `Nikhil Kapoor` (`64,000.00` in Human Resources)

---

## 21. Screenshots Section
Capture genuine terminal screenshots while running the live application locally and save them under `docs/screenshots/`:
1. Run `.\.venv\Scripts\python.exe src\employee_management\main.py` and capture the Main Menu (`main_menu.png`).
2. Run Option `4 -> 2` (Department Summary) and capture the aligned ASCII table (`department_analytics.png`).
3. Run `.\.venv\Scripts\python.exe -m pytest` and capture the passing unit + integration summary (`pytest_report.png`).

---

## 22. Future Enhancements
- Export analytics reports directly to CSV/PDF files with timestamped audit headers.
- Role-based administrator authentication (hashed credentials via PBKDF2/Argon2).
- Lightweight REST API layer (FastAPI) reusing the existing `services/` and `repositories/`.
