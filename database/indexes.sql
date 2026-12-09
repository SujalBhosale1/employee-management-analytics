-- ============================================================================
-- Employee Management & Analytics System - Targeted Indexes
-- Note: Indexes speed up filtered lookups, joins, and range scans, at the cost
-- of additional disk storage and slightly slower INSERT/UPDATE/DELETE writes.
-- ============================================================================

USE employee_management;

-- Speeds up department joins, searches by department, and GROUP BY department_id
CREATE INDEX idx_employees_department_id
    ON employees (department_id);

-- Speeds up filtering ACTIVE vs INACTIVE workforce and active-employee views
CREATE INDEX idx_employees_employment_status
    ON employees (employment_status);

-- Speeds up date-range filters and YEAR(hire_date) / recent-hire reporting
CREATE INDEX idx_employees_hire_date
    ON employees (hire_date);

-- Composite covering lookup for current/historical salary timelines per employee
CREATE INDEX idx_salary_history_emp_dates
    ON salary_history (employee_id, effective_from, effective_to);

-- Inspect created indexes and cardinality (demonstration queries):
-- SHOW INDEX FROM employees;
-- SHOW INDEX FROM salary_history;
-- SELECT TABLE_NAME, INDEX_NAME, COLUMN_NAME, NON_UNIQUE, SEQ_IN_INDEX
-- FROM INFORMATION_SCHEMA.STATISTICS
-- WHERE TABLE_SCHEMA = DATABASE()
-- ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX;
