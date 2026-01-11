-- ==================== KEKA HR DATABASE SCHEMA ====================
-- Run this SQL to create the database structure

-- Drop existing tables (in reverse order of dependencies)
DROP TABLE IF EXISTS payslips CASCADE;
DROP TABLE IF EXISTS attendance CASCADE;
DROP TABLE IF EXISTS leave_requests CASCADE;
DROP TABLE IF EXISTS leave_balances CASCADE;
DROP TABLE IF EXISTS timesheets CASCADE;
DROP TABLE IF EXISTS project_allocations CASCADE;
DROP TABLE IF EXISTS projects CASCADE;
DROP TABLE IF EXISTS employees CASCADE;
DROP TABLE IF EXISTS holidays CASCADE;
DROP TYPE IF EXISTS leave_type CASCADE;
DROP TYPE IF EXISTS leave_status CASCADE;
DROP TYPE IF EXISTS timesheet_status CASCADE;
DROP TYPE IF EXISTS attendance_status CASCADE;
DROP TYPE IF EXISTS employee_role CASCADE;

-- ==================== ENUMS ====================

CREATE TYPE employee_role AS ENUM ('employee', 'team_lead', 'manager', 'hr', 'admin');
CREATE TYPE leave_type AS ENUM ('casual', 'sick', 'earned', 'compensatory', 'unpaid');
CREATE TYPE leave_status AS ENUM ('pending', 'approved', 'rejected', 'cancelled');
CREATE TYPE timesheet_status AS ENUM ('draft', 'submitted', 'approved', 'rejected');
CREATE TYPE attendance_status AS ENUM ('present', 'absent', 'late', 'half_day', 'work_from_home');

-- ==================== TABLES ====================

-- Employees table
CREATE TABLE employees (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    designation VARCHAR(100) NOT NULL,
    role employee_role DEFAULT 'employee',
    department VARCHAR(100) NOT NULL,
    manager_id INTEGER REFERENCES employees(id),
    joining_date DATE NOT NULL,
    phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Projects table
CREATE TABLE projects (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    client VARCHAR(200) NOT NULL,
    description TEXT,
    start_date DATE NOT NULL,
    end_date DATE,
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Project allocations (many-to-many between employees and projects)
CREATE TABLE project_allocations (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER REFERENCES employees(id) ON DELETE CASCADE,
    project_id INTEGER REFERENCES projects(id) ON DELETE CASCADE,
    role VARCHAR(100) NOT NULL,
    allocation_percentage INTEGER CHECK (allocation_percentage BETWEEN 1 AND 100),
    start_date DATE NOT NULL,
    end_date DATE,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(employee_id, project_id, start_date)
);

-- Timesheets table
CREATE TABLE timesheets (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER REFERENCES employees(id) ON DELETE CASCADE,
    project_id INTEGER REFERENCES projects(id) ON DELETE CASCADE,
    date DATE NOT NULL,
    hours DECIMAL(4,2) CHECK (hours BETWEEN 0 AND 24),
    description TEXT,
    status timesheet_status DEFAULT 'draft',
    approved_by INTEGER REFERENCES employees(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(employee_id, project_id, date)
);

-- Leave balances table
CREATE TABLE leave_balances (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER REFERENCES employees(id) ON DELETE CASCADE UNIQUE,
    casual INTEGER DEFAULT 12,
    sick INTEGER DEFAULT 7,
    earned INTEGER DEFAULT 15,
    compensatory INTEGER DEFAULT 0,
    year INTEGER DEFAULT EXTRACT(YEAR FROM CURRENT_DATE),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Leave requests table
CREATE TABLE leave_requests (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER REFERENCES employees(id) ON DELETE CASCADE,
    type leave_type NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    days INTEGER NOT NULL,
    reason TEXT,
    status leave_status DEFAULT 'pending',
    approved_by INTEGER REFERENCES employees(id),
    approved_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Attendance table
CREATE TABLE attendance (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER REFERENCES employees(id) ON DELETE CASCADE,
    date DATE NOT NULL,
    check_in TIME,
    check_out TIME,
    total_hours DECIMAL(4,2),
    status attendance_status DEFAULT 'present',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(employee_id, date)
);

-- Payslips table
CREATE TABLE payslips (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER REFERENCES employees(id) ON DELETE CASCADE,
    month VARCHAR(20) NOT NULL,
    gross DECIMAL(12,2) NOT NULL,
    deductions DECIMAL(12,2) NOT NULL,
    net DECIMAL(12,2) NOT NULL,
    basic DECIMAL(12,2),
    hra DECIMAL(12,2),
    special_allowance DECIMAL(12,2),
    pf DECIMAL(12,2),
    tax DECIMAL(12,2),
    paid_on DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(employee_id, month)
);

-- Holidays table
CREATE TABLE holidays (
    id SERIAL PRIMARY KEY,
    date DATE NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    type VARCHAR(50) DEFAULT 'national',
    description TEXT
);

-- ==================== INDEXES ====================

CREATE INDEX idx_employees_manager ON employees(manager_id);
CREATE INDEX idx_employees_department ON employees(department);
CREATE INDEX idx_timesheets_employee_date ON timesheets(employee_id, date);
CREATE INDEX idx_leave_requests_employee ON leave_requests(employee_id);
CREATE INDEX idx_leave_requests_status ON leave_requests(status);
CREATE INDEX idx_attendance_employee_date ON attendance(employee_id, date);
CREATE INDEX idx_payslips_employee_month ON payslips(employee_id, month);


-- ==================== DUMMY DATA ====================

-- Insert employees
INSERT INTO employees (id, name, email, designation, role, department, manager_id, joining_date, phone) VALUES
(1, 'Priya Sharma', 'priya.sharma@company.com', 'Senior Developer', 'team_lead', 'Engineering', 4, '2021-03-15', '+91 98765 43210'),
(2, 'Rahul Verma', 'rahul.verma@company.com', 'Software Developer', 'employee', 'Engineering', 1, '2022-06-01', '+91 98765 43211'),
(3, 'Anita Desai', 'anita.desai@company.com', 'QA Engineer', 'employee', 'Engineering', 1, '2022-08-15', '+91 98765 43212'),
(4, 'Vikram Singh', 'vikram.singh@company.com', 'Engineering Manager', 'manager', 'Engineering', NULL, '2020-01-10', '+91 98765 43213'),
(5, 'Meera Patel', 'meera.patel@company.com', 'HR Manager', 'hr', 'Human Resources', NULL, '2019-11-20', '+91 98765 43214'),
(6, 'Arjun Reddy', 'arjun.reddy@company.com', 'DevOps Engineer', 'employee', 'Engineering', 1, '2023-01-10', '+91 98765 43215'),
(7, 'Sneha Gupta', 'sneha.gupta@company.com', 'UI/UX Designer', 'employee', 'Design', 4, '2022-11-01', '+91 98765 43216'),
(8, 'Karan Mehta', 'karan.mehta@company.com', 'Product Manager', 'team_lead', 'Product', 4, '2021-08-15', '+91 98765 43217');

-- Reset sequence
SELECT setval('employees_id_seq', (SELECT MAX(id) FROM employees));

-- Insert projects
INSERT INTO projects (id, name, client, description, start_date, end_date, status) VALUES
(1, 'Project Alpha', 'TechCorp Inc.', 'Enterprise resource planning system', '2024-01-15', NULL, 'active'),
(2, 'Project Beta', 'FinanceHub', 'Financial analytics dashboard', '2024-06-01', '2025-03-31', 'active'),
(3, 'Project Gamma', 'RetailMax', 'E-commerce platform modernization', '2024-10-01', '2025-02-28', 'active'),
(4, 'Project Delta', 'HealthFirst', 'Healthcare management system', '2024-08-01', NULL, 'active');

SELECT setval('projects_id_seq', (SELECT MAX(id) FROM projects));

-- Insert project allocations
INSERT INTO project_allocations (employee_id, project_id, role, allocation_percentage, start_date, end_date, is_active) VALUES
(1, 1, 'Tech Lead', 60, '2024-01-15', NULL, true),
(1, 2, 'Developer', 40, '2024-06-01', '2025-03-31', true),
(2, 1, 'Frontend Developer', 80, '2024-03-01', NULL, true),
(2, 3, 'Developer', 20, '2024-10-01', '2025-02-28', true),
(3, 1, 'QA Lead', 50, '2024-02-01', NULL, true),
(3, 2, 'QA Engineer', 50, '2024-06-01', '2025-03-31', true),
(6, 1, 'DevOps Engineer', 100, '2024-02-01', NULL, true),
(7, 1, 'UI Designer', 60, '2024-01-15', NULL, true),
(7, 4, 'UX Designer', 40, '2024-08-01', NULL, true),
(8, 1, 'Product Manager', 50, '2024-01-15', NULL, true),
(8, 4, 'Product Owner', 50, '2024-08-01', NULL, true);

-- Insert timesheets (current week: 2025-01-06 to 2025-01-12)
INSERT INTO timesheets (employee_id, project_id, date, hours, description, status) VALUES
-- Priya Sharma (ID: 1)
(1, 1, '2025-01-06', 8.5, 'Feature development - user auth module', 'submitted'),
(1, 1, '2025-01-07', 8.0, 'Code review and bug fixes', 'submitted'),
(1, 2, '2025-01-08', 9.0, 'API integration for analytics', 'submitted'),
(1, 1, '2025-01-09', 8.0, 'Sprint planning and documentation', 'submitted'),
(1, 2, '2025-01-10', 9.0, 'Testing and deployment preparation', 'submitted'),
-- Rahul Verma (ID: 2)
(2, 1, '2025-01-06', 8.0, 'Frontend component development', 'draft'),
(2, 1, '2025-01-07', 7.5, 'UI components implementation', 'draft'),
(2, 1, '2025-01-08', 8.0, 'Bug fixes for user dashboard', 'draft'),
(2, 3, '2025-01-09', 7.0, 'Research and POC for new feature', 'draft'),
(2, 3, '2025-01-10', 7.5, 'Implementation of search module', 'draft'),
-- Anita Desai (ID: 3)
(3, 1, '2025-01-06', 8.0, 'Test case development', 'submitted'),
(3, 1, '2025-01-07', 8.0, 'Regression testing', 'submitted'),
(3, 2, '2025-01-08', 8.0, 'Integration testing', 'submitted'),
(3, 2, '2025-01-09', 8.0, 'Bug verification', 'submitted'),
(3, 1, '2025-01-10', 8.0, 'UAT support', 'submitted'),
-- Arjun Reddy (ID: 6)
(6, 1, '2025-01-06', 8.0, 'CI/CD pipeline maintenance', 'submitted'),
(6, 1, '2025-01-07', 9.0, 'Kubernetes cluster optimization', 'submitted'),
(6, 1, '2025-01-08', 8.5, 'Monitoring setup', 'submitted'),
(6, 1, '2025-01-09', 8.0, 'Security patch deployment', 'submitted'),
(6, 1, '2025-01-10', 8.5, 'Infrastructure documentation', 'submitted');

-- Insert leave balances
INSERT INTO leave_balances (employee_id, casual, sick, earned, compensatory, year) VALUES
(1, 8, 5, 12, 2, 2025),
(2, 6, 7, 8, 0, 2025),
(3, 4, 6, 10, 1, 2025),
(4, 10, 7, 15, 3, 2025),
(5, 12, 7, 18, 0, 2025),
(6, 10, 7, 10, 2, 2025),
(7, 9, 6, 12, 0, 2025),
(8, 7, 7, 14, 1, 2025);

-- Insert leave requests
INSERT INTO leave_requests (employee_id, type, start_date, end_date, days, reason, status, approved_by, approved_at) VALUES
-- Past approved leaves
(1, 'casual', '2024-12-24', '2024-12-26', 3, 'Christmas vacation with family', 'approved', 4, '2024-12-20 10:30:00'),
(1, 'sick', '2024-11-15', '2024-11-15', 1, 'Not feeling well - fever', 'approved', 4, '2024-11-15 09:00:00'),
(2, 'earned', '2024-12-30', '2025-01-01', 3, 'New Year celebration', 'approved', 1, '2024-12-25 11:00:00'),
(3, 'sick', '2024-12-10', '2024-12-11', 2, 'Severe cold and fever', 'approved', 1, '2024-12-10 08:30:00'),
(6, 'casual', '2024-12-27', '2024-12-27', 1, 'Personal appointment', 'approved', 1, '2024-12-24 14:00:00'),
-- Pending leaves
(2, 'casual', '2025-01-20', '2025-01-21', 2, 'Personal work - bank and documentation', 'pending', NULL, NULL),
(7, 'earned', '2025-02-14', '2025-02-17', 3, 'Short vacation', 'pending', NULL, NULL),
(3, 'compensatory', '2025-01-25', '2025-01-25', 1, 'Worked on weekend', 'pending', NULL, NULL);

-- Insert attendance records (last 7 working days)
INSERT INTO attendance (employee_id, date, check_in, check_out, total_hours, status) VALUES
-- Priya Sharma (ID: 1)
(1, '2025-01-10', '09:15', '18:30', 9.25, 'present'),
(1, '2025-01-09', '09:00', '18:00', 9.0, 'present'),
(1, '2025-01-08', '09:30', '19:00', 9.5, 'present'),
(1, '2025-01-07', '09:10', '18:15', 9.08, 'present'),
(1, '2025-01-06', '09:05', '18:00', 8.92, 'present'),
(1, '2025-01-03', '09:00', '17:30', 8.5, 'present'),
(1, '2025-01-02', '09:20', '18:20', 9.0, 'present'),
-- Rahul Verma (ID: 2)
(2, '2025-01-10', '09:45', '18:00', 8.25, 'present'),
(2, '2025-01-09', '09:30', '17:45', 8.25, 'present'),
(2, '2025-01-08', '10:00', '18:30', 8.5, 'late'),
(2, '2025-01-07', '09:15', '18:00', 8.75, 'present'),
(2, '2025-01-06', '09:00', '17:30', 8.5, 'present'),
(2, '2025-01-03', '09:10', '17:40', 8.5, 'present'),
(2, '2025-01-02', '09:00', '18:00', 9.0, 'present'),
-- Anita Desai (ID: 3)
(3, '2025-01-10', '09:00', '18:00', 9.0, 'present'),
(3, '2025-01-09', '09:05', '18:05', 9.0, 'present'),
(3, '2025-01-08', '09:00', '17:30', 8.5, 'present'),
(3, '2025-01-07', '09:15', '18:15', 9.0, 'present'),
(3, '2025-01-06', '09:30', '18:00', 8.5, 'present'),
-- Arjun Reddy (ID: 6) - some WFH
(6, '2025-01-10', '09:00', '18:30', 9.5, 'work_from_home'),
(6, '2025-01-09', '09:00', '18:00', 9.0, 'present'),
(6, '2025-01-08', '09:30', '19:00', 9.5, 'present'),
(6, '2025-01-07', '09:00', '18:00', 9.0, 'work_from_home'),
(6, '2025-01-06', '09:00', '18:30', 9.5, 'present');

-- Insert payslips
INSERT INTO payslips (employee_id, month, gross, deductions, net, basic, hra, special_allowance, pf, tax, paid_on) VALUES
(1, 'December 2024', 125000.00, 28750.00, 96250.00, 50000.00, 25000.00, 50000.00, 6000.00, 22750.00, '2024-12-28'),
(2, 'December 2024', 85000.00, 17850.00, 67150.00, 34000.00, 17000.00, 34000.00, 4080.00, 13770.00, '2024-12-28'),
(3, 'December 2024', 75000.00, 15000.00, 60000.00, 30000.00, 15000.00, 30000.00, 3600.00, 11400.00, '2024-12-28'),
(4, 'December 2024', 175000.00, 45500.00, 129500.00, 70000.00, 35000.00, 70000.00, 8400.00, 37100.00, '2024-12-28'),
(5, 'December 2024', 150000.00, 37500.00, 112500.00, 60000.00, 30000.00, 60000.00, 7200.00, 30300.00, '2024-12-28'),
(6, 'December 2024', 95000.00, 20900.00, 74100.00, 38000.00, 19000.00, 38000.00, 4560.00, 16340.00, '2024-12-28'),
(7, 'December 2024', 90000.00, 19350.00, 70650.00, 36000.00, 18000.00, 36000.00, 4320.00, 15030.00, '2024-12-28'),
(8, 'December 2024', 140000.00, 34300.00, 105700.00, 56000.00, 28000.00, 56000.00, 6720.00, 27580.00, '2024-12-28'),
-- November payslips
(1, 'November 2024', 125000.00, 28750.00, 96250.00, 50000.00, 25000.00, 50000.00, 6000.00, 22750.00, '2024-11-28'),
(2, 'November 2024', 85000.00, 17850.00, 67150.00, 34000.00, 17000.00, 34000.00, 4080.00, 13770.00, '2024-11-28');

-- Insert holidays for 2025
INSERT INTO holidays (date, name, type, description) VALUES
('2025-01-01', 'New Year''s Day', 'national', 'New Year celebration'),
('2025-01-14', 'Makar Sankranti', 'national', 'Harvest festival'),
('2025-01-26', 'Republic Day', 'national', 'Republic Day of India'),
('2025-03-14', 'Holi', 'national', 'Festival of colors'),
('2025-04-14', 'Ambedkar Jayanti', 'national', 'Birth anniversary of Dr. B.R. Ambedkar'),
('2025-04-18', 'Good Friday', 'national', 'Christian observance'),
('2025-05-01', 'May Day', 'national', 'International Workers'' Day'),
('2025-08-15', 'Independence Day', 'national', 'Independence Day of India'),
('2025-08-27', 'Janmashtami', 'national', 'Birth of Lord Krishna'),
('2025-10-02', 'Gandhi Jayanti', 'national', 'Birth anniversary of Mahatma Gandhi'),
('2025-10-20', 'Dussehra', 'national', 'Victory of good over evil'),
('2025-11-01', 'Diwali', 'national', 'Festival of lights'),
('2025-11-05', 'Bhai Dooj', 'optional', 'Celebration of sibling bond'),
('2025-12-25', 'Christmas', 'national', 'Christmas Day');

-- ==================== VERIFICATION QUERIES ====================

-- Check all data was inserted correctly
SELECT 'Employees' as table_name, COUNT(*) as count FROM employees
UNION ALL SELECT 'Projects', COUNT(*) FROM projects
UNION ALL SELECT 'Project Allocations', COUNT(*) FROM project_allocations
UNION ALL SELECT 'Timesheets', COUNT(*) FROM timesheets
UNION ALL SELECT 'Leave Balances', COUNT(*) FROM leave_balances
UNION ALL SELECT 'Leave Requests', COUNT(*) FROM leave_requests
UNION ALL SELECT 'Attendance', COUNT(*) FROM attendance
UNION ALL SELECT 'Payslips', COUNT(*) FROM payslips
UNION ALL SELECT 'Holidays', COUNT(*) FROM holidays;
