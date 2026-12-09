-- ============================================================================
-- Employee Management & Analytics System - ANSI SQL & MySQL 8 Showcase Queries
-- Covers every SQL requirement: Operators, Functions, Clauses, 5 Join Types,
-- 5 Subqueries, 15 Business Analytics Reports, Views, Indexes, and EXPLAIN.
-- ============================================================================

USE employee_management;

-- ----------------------------------------------------------------------------
-- SECTION A: SELECT, DISTINCT, Operators (AND, OR, NOT, IN, BETWEEN, LIKE, IS NULL)
-- ----------------------------------------------------------------------------
SELECT DISTINCT job_title
FROM employees
WHERE employment_status = 'ACTIVE'
ORDER BY job_title;

SELECT employee_id, first_name, last_name, job_title, hire_date
FROM employees
WHERE department_id IN (1, 2, 5)
  AND employment_status = 'ACTIVE'
  AND NOT (job_title LIKE '%Support%')
  AND hire_date BETWEEN '2020-01-01' AND '2024-12-31'
ORDER BY hire_date ASC
LIMIT 10;

-- Employees with no assigned manager (IS NULL) or matching name pattern (LIKE)
SELECT employee_id, CONCAT(first_name, ' ', last_name) AS full_name, job_title
FROM employees
WHERE manager_id IS NULL OR first_name LIKE 'A%';

-- ----------------------------------------------------------------------------
-- SECTION B: Aggregate, String (CONCAT, UPPER, LOWER, LENGTH), Date Functions
-- ----------------------------------------------------------------------------
SELECT
    employee_id,
    CONCAT(UPPER(last_name), ', ', first_name) AS formatted_name,
    LOWER(email) AS normalized_email,
    LENGTH(email) AS email_length,
    YEAR(hire_date) AS hire_year,
    MONTH(hire_date) AS hire_month,
    DATEDIFF(CURDATE(), hire_date) AS tenure_days
FROM employees
ORDER BY tenure_days DESC
LIMIT 10;

-- ----------------------------------------------------------------------------
-- SECTION C: WHERE, GROUP BY, HAVING, ORDER BY, LIMIT
-- ----------------------------------------------------------------------------
SELECT
    d.department_name,
    COUNT(e.employee_id) AS active_staff,
    ROUND(AVG(sh.salary_amount), 2) AS avg_current_salary
FROM departments d
INNER JOIN employees e ON d.department_id = e.department_id
INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
WHERE e.employment_status = 'ACTIVE'
GROUP BY d.department_id, d.department_name
HAVING COUNT(e.employee_id) >= 2
ORDER BY avg_current_salary DESC
LIMIT 5;

-- ----------------------------------------------------------------------------
-- SECTION D: SQL JOINS (INNER, LEFT, SELF, Multi-Table, RIGHT JOIN)
-- ----------------------------------------------------------------------------
-- 1. INNER JOIN: Employees with their department names
SELECT e.employee_id, CONCAT(e.first_name, ' ', e.last_name) AS full_name, d.department_name
FROM employees e
INNER JOIN departments d ON e.department_id = d.department_id;

-- 2. LEFT JOIN: All departments including departments with 0 employees
SELECT d.department_id, d.department_name, COUNT(e.employee_id) AS employee_count
FROM departments d
LEFT JOIN employees e ON d.department_id = e.department_id
GROUP BY d.department_id, d.department_name;

-- 3. SELF JOIN: Employees alongside manager names
SELECT
    e.employee_id,
    CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
    COALESCE(CONCAT(m.first_name, ' ', m.last_name), 'No Manager') AS manager_name
FROM employees e
LEFT JOIN employees m ON e.manager_id = m.employee_id;

-- 4. Multi-Table JOIN: Employee + Department + Current Salary
SELECT
    e.employee_id,
    CONCAT(e.first_name, ' ', e.last_name) AS full_name,
    d.department_name,
    d.location,
    sh.salary_amount
FROM employees e
INNER JOIN departments d ON e.department_id = d.department_id
INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL;

-- 5. RIGHT JOIN: Preserves all right-table rows (e.g., listing every department
--    even if matched from the employee table on the left). Useful when querying
--    from an activity/employee table on the left while retaining every master department.
SELECT
    d.department_id,
    d.department_name,
    e.employee_id,
    CONCAT(e.first_name, ' ', e.last_name) AS employee_name
FROM employees e
RIGHT JOIN departments d ON e.department_id = d.department_id
ORDER BY d.department_id, e.employee_id;

-- ----------------------------------------------------------------------------
-- SECTION E: SUBQUERIES (5 Core Patterns)
-- ----------------------------------------------------------------------------
-- 1. Employees earning more than the company's average current salary
SELECT e.employee_id, CONCAT(e.first_name, ' ', e.last_name) AS full_name, sh.salary_amount
FROM employees e
INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
WHERE sh.salary_amount > (
    SELECT AVG(salary_amount) FROM salary_history WHERE effective_to IS NULL
)
ORDER BY sh.salary_amount DESC;

-- 2. Employees earning the maximum current salary
SELECT e.employee_id, CONCAT(e.first_name, ' ', e.last_name) AS full_name, sh.salary_amount
FROM employees e
INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
WHERE sh.salary_amount = (
    SELECT MAX(salary_amount) FROM salary_history WHERE effective_to IS NULL
);

-- 3. Departments having more employees than average department headcount
SELECT d.department_id, d.department_name, COUNT(e.employee_id) AS headcount
FROM departments d
LEFT JOIN employees e ON d.department_id = e.department_id
GROUP BY d.department_id, d.department_name
HAVING COUNT(e.employee_id) > (
    SELECT AVG(dept_count)
    FROM (
        SELECT COUNT(emp.employee_id) AS dept_count
        FROM departments dept
        LEFT JOIN employees emp ON dept.department_id = emp.department_id
        GROUP BY dept.department_id
    ) AS dept_counts
);

-- 4. Employees working in departments located in a specified location (e.g., 'Bengaluru')
SELECT employee_id, CONCAT(first_name, ' ', last_name) AS full_name, job_title
FROM employees
WHERE department_id IN (
    SELECT department_id FROM departments WHERE location = 'Bengaluru'
);

-- 5. Correlated Subquery: Employees earning above their own department's average salary
SELECT
    e.employee_id,
    CONCAT(e.first_name, ' ', e.last_name) AS full_name,
    d.department_name,
    sh.salary_amount
FROM employees e
INNER JOIN departments d ON e.department_id = d.department_id
INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
WHERE sh.salary_amount > (
    SELECT AVG(sh2.salary_amount)
    FROM employees e2
    INNER JOIN salary_history sh2 ON e2.employee_id = sh2.employee_id AND sh2.effective_to IS NULL
    WHERE e2.department_id = e.department_id
)
ORDER BY d.department_name, sh.salary_amount DESC;

-- ----------------------------------------------------------------------------
-- SECTION F/G: View Retrieval, Metadata Inspection & EXPLAIN Query Plan
-- ----------------------------------------------------------------------------
SELECT * FROM v_employee_directory LIMIT 5;
SELECT * FROM v_department_salary_summary;
SELECT * FROM v_active_employees LIMIT 5;

SHOW INDEX FROM employees;

SELECT TABLE_NAME, INDEX_NAME, COLUMN_NAME, NON_UNIQUE, SEQ_IN_INDEX
FROM INFORMATION_SCHEMA.STATISTICS
WHERE TABLE_SCHEMA = DATABASE()
ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX;

EXPLAIN
SELECT e.employee_id, e.first_name, sh.salary_amount
FROM employees e
INNER JOIN salary_history sh ON e.employee_id = sh.employee_id AND sh.effective_to IS NULL
WHERE e.department_id = 1 AND e.employment_status = 'ACTIVE';
