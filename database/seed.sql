-- ============================================================================
-- Employee Management & Analytics System - Idempotent Sample Seed Data
-- Includes:
--   - 6 Departments (1 intentionally empty to demonstrate LEFT JOIN)
--   - 22 Fictional Employees (Active + Inactive, Managers + Direct Reports)
--   - Multi-period Salary History records with increments & current salaries
-- Safe to run multiple times without creating duplicate rows.
-- ============================================================================

USE employee_management;

-- ----------------------------------------------------------------------------
-- 1. Seed Departments (6 total; Research & Innovation starts with 0 employees)
-- ----------------------------------------------------------------------------
INSERT IGNORE INTO departments (department_id, department_name, location) VALUES
    (1, 'Engineering',           'Bengaluru'),
    (2, 'Data Analytics',        'Pune'),
    (3, 'Human Resources',       'Mumbai'),
    (4, 'Finance',               'Hyderabad'),
    (5, 'Cloud Operations',      'Chennai'),
    (6, 'Research & Innovation', 'Delhi');

-- ----------------------------------------------------------------------------
-- 2. Seed Employees (22 fictional employees across Depts 1-5; 2 INACTIVE)
-- ----------------------------------------------------------------------------
INSERT IGNORE INTO employees (
    employee_id, first_name, last_name, email, phone, job_title,
    department_id, manager_id, hire_date, employment_status
) VALUES
    -- Top-level Department Heads (manager_id IS NULL)
    (1,  'Aarav',    'Sharma',      'aarav.sharma@novatech.example',      '+91-9820011001', 'VP of Engineering',          1, NULL, '2020-01-15', 'ACTIVE'),
    (2,  'Priya',    'Deshmukh',    'priya.deshmukh@novatech.example',    '+91-9820011002', 'Head of Analytics',          2, NULL, '2020-03-10', 'ACTIVE'),
    (3,  'Vikram',   'Nair',        'vikram.nair@novatech.example',       '+91-9820011003', 'HR Director',                3, NULL, '2019-11-01', 'ACTIVE'),
    (4,  'Meera',    'Kulkarni',    'meera.kulkarni@novatech.example',    '+91-9820011004', 'Finance Controller',         4, NULL, '2020-06-20', 'ACTIVE'),
    (5,  'Rohan',    'Iyer',        'rohan.iyer@novatech.example',        '+91-9820011005', 'Cloud Infrastructure Lead',  5, NULL, '2021-02-08', 'ACTIVE'),

    -- Engineering Team (Dept 1, reporting to Aarav [1])
    (6,  'Ananya',   'Verma',       'ananya.verma@novatech.example',      '+91-9820011006', 'Senior Backend Engineer',    1, 1, '2021-07-12', 'ACTIVE'),
    (7,  'Karthik',  'Rao',         'karthik.rao@novatech.example',       '+91-9820011007', 'Backend Engineer',           1, 1, '2022-04-04', 'ACTIVE'),
    (8,  'Sneha',    'Patil',       'sneha.patil@novatech.example',       '+91-9820011008', 'QA Automation Engineer',     1, 6, '2023-01-16', 'ACTIVE'),
    (9,  'Devansh',  'Gupta',       'devansh.gupta@novatech.example',     '+91-9820011009', 'Software Engineer',          1, 6, CONCAT(YEAR(CURDATE()), '-02-10'), 'ACTIVE'),
    (10, 'Neha',     'Joshi',       'neha.joshi@novatech.example',        '+91-9820011010', 'Senior Backend Engineer',    1, 1, '2021-09-01', 'ACTIVE'),
    (11, 'Siddharth','Menon',       'siddharth.menon@novatech.example',   '+91-9820011011', 'Software Engineer',          1, 10,'2022-11-14', 'INACTIVE'),

    -- Data Analytics Team (Dept 2, reporting to Priya [2])
    (12, 'Ishita',   'Banerjee',    'ishita.banerjee@novatech.example',   '+91-9820011012', 'Lead Data Analyst',          2, 2, '2021-05-19', 'ACTIVE'),
    (13, 'Arjun',    'Malhotra',    'arjun.malhotra@novatech.example',    '+91-9820011013', 'Data Analyst',               2, 12,'2023-06-05', 'ACTIVE'),
    (14, 'Kavya',    'Reddy',       'kavya.reddy@novatech.example',       '+91-9820011014', 'BI Developer',               2, 12, CONCAT(YEAR(CURDATE()), '-04-01'), 'ACTIVE'),
    (15, 'Manish',   'Tiwari',      'manish.tiwari@novatech.example',     '+91-9820011015', 'Data Analyst',               2, 2, '2022-08-22', 'INACTIVE'),

    -- Human Resources Team (Dept 3, reporting to Vikram [3])
    (16, 'Pooja',    'Bhatt',       'pooja.bhatt@novatech.example',       '+91-9820011016', 'Talent Acquisition Lead',    3, 3, '2022-01-10', 'ACTIVE'),
    (17, 'Nikhil',   'Kapoor',      'nikhil.kapoor@novatech.example',     '+91-9820011017', 'HR Specialist',              3, 16, CONCAT(YEAR(CURDATE()), '-05-15'), 'ACTIVE'),

    -- Finance Team (Dept 4, reporting to Meera [4])
    (18, 'Tanvi',    'Saxena',      'tanvi.saxena@novatech.example',      '+91-9820011018', 'Senior Financial Analyst',   4, 4, '2021-10-18', 'ACTIVE'),
    (19, 'Harsh',    'Agarwal',     'harsh.agarwal@novatech.example',     '+91-9820011019', 'Accounts Executive',         4, 18,'2023-09-11', 'ACTIVE'),

    -- Cloud Operations Team (Dept 5, reporting to Rohan [5])
    (20, 'Aditi',    'Nambiar',     'aditi.nambiar@novatech.example',     '+91-9820011020', 'Site Reliability Engineer',  5, 5, '2022-03-07', 'ACTIVE'),
    (21, 'Yash',     'Chauhan',     'yash.chauhan@novatech.example',      '+91-9820011021', 'Database Administrator',     5, 5, '2021-12-01', 'ACTIVE'),
    (22, 'Ritu',     'Choudhary',   'ritu.choudhary@novatech.example',    '+91-9820011022', 'Cloud Support Engineer',     5, 20, CONCAT(YEAR(CURDATE()), '-07-08'), 'ACTIVE');

-- ----------------------------------------------------------------------------
-- 3. Seed Salary History (28 rows: closed prior bands + 22 current salaries)
-- ----------------------------------------------------------------------------
INSERT IGNORE INTO salary_history (
    salary_id, employee_id, salary_amount, effective_from, effective_to
) VALUES
    -- Historical increments (closed rows with effective_to NOT NULL)
    (1,  1,  180000.00, '2020-01-15', '2022-03-31'),
    (2,  1,  215000.00, '2022-04-01', '2024-03-31'),
    (3,  6,  110000.00, '2021-07-12', '2023-06-30'),
    (4,  12,  95000.00, '2021-05-19', '2023-05-31'),
    (5,  18,  88000.00, '2021-10-18', '2024-01-01'),
    (6,  21, 102000.00, '2021-12-01', '2023-12-31'),

    -- Current Salaries (effective_to IS NULL -> enforced unique per employee)
    (7,  1,  250000.00, '2024-04-01', NULL),
    (8,  2,  210000.00, '2020-03-10', NULL),
    (9,  3,  195000.00, '2019-11-01', NULL),
    (10, 4,  205000.00, '2020-06-20', NULL),
    (11, 5,  190000.00, '2021-02-08', NULL),
    (12, 6,  145000.00, '2023-07-01', NULL),
    (13, 7,   98000.00, '2022-04-04', NULL),
    (14, 8,   78000.00, '2023-01-16', NULL),
    (15, 9,   72000.00, CONCAT(YEAR(CURDATE()), '-02-10'), NULL),
    (16, 10, 142000.00, '2021-09-01', NULL),
    (17, 11,  85000.00, '2022-11-14', NULL),
    (18, 12, 130000.00, '2023-06-01', NULL),
    (19, 13,  82000.00, '2023-06-05', NULL),
    (20, 14,  76000.00, CONCAT(YEAR(CURDATE()), '-04-01'), NULL),
    (21, 15,  74000.00, '2022-08-22', NULL),
    (22, 16,  92000.00, '2022-01-10', NULL),
    (23, 17,  64000.00, CONCAT(YEAR(CURDATE()), '-05-15'), NULL),
    (24, 18, 112000.00, '2024-01-02', NULL),
    (25, 19,  68000.00, '2023-09-11', NULL),
    (26, 20, 125000.00, '2022-03-07', NULL),
    (27, 21, 128000.00, '2024-01-01', NULL),
    (28, 22,  70000.00, CONCAT(YEAR(CURDATE()), '-07-08'), NULL);
