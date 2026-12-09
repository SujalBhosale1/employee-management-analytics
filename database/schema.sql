-- ============================================================================
-- Employee Management & Analytics System - MySQL 8.0 Relational Schema
-- ============================================================================

CREATE DATABASE IF NOT EXISTS employee_management
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE employee_management;

-- ----------------------------------------------------------------------------
-- Table 1: departments
-- Stores organizational departments with unique names.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS departments (
    department_id   INT             AUTO_INCREMENT PRIMARY KEY,
    department_name VARCHAR(100)    NOT NULL,
    location        VARCHAR(100)    NOT NULL DEFAULT 'Headquarters',
    created_at      TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_departments_name UNIQUE (department_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table 2: employees
-- Stores employee master data, department assignment, and self-referencing manager.
-- ON DELETE RESTRICT prevents deleting a department with assigned employees.
-- ON DELETE SET NULL clears manager_id if a manager record were ever removed.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS employees (
    employee_id       INT             AUTO_INCREMENT PRIMARY KEY,
    first_name        VARCHAR(50)     NOT NULL,
    last_name         VARCHAR(50)     NOT NULL,
    email             VARCHAR(150)    NOT NULL,
    phone             VARCHAR(20)     NULL,
    job_title         VARCHAR(100)    NOT NULL,
    department_id     INT             NOT NULL,
    manager_id        INT             NULL,
    hire_date         DATE            NOT NULL,
    employment_status VARCHAR(20)     NOT NULL DEFAULT 'ACTIVE',
    created_at        TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_employees_email UNIQUE (email),
    CONSTRAINT fk_employees_department
        FOREIGN KEY (department_id)
        REFERENCES departments (department_id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CONSTRAINT fk_employees_manager
        FOREIGN KEY (manager_id)
        REFERENCES employees (employee_id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CONSTRAINT chk_employees_status
        CHECK (employment_status IN ('ACTIVE', 'INACTIVE'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Table 3: salary_history
-- Stores temporal compensation history using DECIMAL(12,2) for exact money math.
-- Stored generated column + unique index enforces at most ONE active salary
-- (effective_to IS NULL) per employee directly inside MySQL 8.0.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS salary_history (
    salary_id      INT             AUTO_INCREMENT PRIMARY KEY,
    employee_id    INT             NOT NULL,
    salary_amount  DECIMAL(12, 2)  NOT NULL,
    effective_from DATE            NOT NULL,
    effective_to   DATE            NULL,
    is_current     TINYINT(1)      GENERATED ALWAYS AS (IF(effective_to IS NULL, 1, NULL)) STORED,
    created_at     TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_salary_employee
        FOREIGN KEY (employee_id)
        REFERENCES employees (employee_id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CONSTRAINT chk_salary_positive
        CHECK (salary_amount > 0),
    CONSTRAINT chk_salary_dates
        CHECK (effective_to IS NULL OR effective_to > effective_from),
    CONSTRAINT uq_one_current_salary_per_emp
        UNIQUE (employee_id, is_current)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
