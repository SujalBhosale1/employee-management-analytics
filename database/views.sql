-- ============================================================================
-- Employee Management & Analytics System - MySQL Views
-- ============================================================================

USE employee_management;

-- ----------------------------------------------------------------------------
-- View 1: v_employee_directory
-- Consolidated directory joining employees, departments, self-joined manager,
-- and current open salary record (effective_to IS NULL).
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_employee_directory AS
SELECT
    e.employee_id,
    e.first_name,
    e.last_name,
    CONCAT(e.first_name, ' ', e.last_name) AS full_name,
    e.email,
    e.phone,
    e.job_title,
    e.department_id,
    d.department_name,
    d.location AS department_location,
    e.manager_id,
    CONCAT(m.first_name, ' ', m.last_name) AS manager_name,
    e.hire_date,
    e.employment_status,
    sh.salary_amount AS current_salary,
    sh.effective_from AS salary_effective_from
FROM employees e
INNER JOIN departments d
    ON e.department_id = d.department_id
LEFT JOIN employees m
    ON e.manager_id = m.employee_id
LEFT JOIN salary_history sh
    ON e.employee_id = sh.employee_id
   AND sh.effective_to IS NULL;

-- ----------------------------------------------------------------------------
-- View 2: v_department_salary_summary
-- Uses LEFT JOIN so departments with zero employees are still included.
-- Aggregates active/assigned headcount and current salary metrics per dept.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_department_salary_summary AS
SELECT
    d.department_id,
    d.department_name,
    d.location,
    COUNT(e.employee_id) AS employee_count,
    ROUND(COALESCE(AVG(sh.salary_amount), 0), 2) AS avg_salary,
    ROUND(COALESCE(MIN(sh.salary_amount), 0), 2) AS min_salary,
    ROUND(COALESCE(MAX(sh.salary_amount), 0), 2) AS max_salary,
    ROUND(COALESCE(SUM(sh.salary_amount), 0), 2) AS total_salary_expense
FROM departments d
LEFT JOIN employees e
    ON d.department_id = e.department_id
LEFT JOIN salary_history sh
    ON e.employee_id = sh.employee_id
   AND sh.effective_to IS NULL
GROUP BY d.department_id, d.department_name, d.location;

-- ----------------------------------------------------------------------------
-- View 3: v_active_employees
-- Filtered view of currently ACTIVE employees with department & salary details.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_active_employees AS
SELECT
    employee_id,
    full_name,
    email,
    phone,
    job_title,
    department_id,
    department_name,
    department_location,
    manager_id,
    manager_name,
    hire_date,
    current_salary,
    salary_effective_from
FROM v_employee_directory
WHERE employment_status = 'ACTIVE';
