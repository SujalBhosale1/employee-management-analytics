"""Interactive menu-driven CLI application for Employee Management & Analytics."""

from __future__ import annotations

import logging
from typing import Callable

from employee_management.exceptions import EmployeeManagementError
from employee_management.services.analytics_service import AnalyticsService
from employee_management.services.department_service import DepartmentService
from employee_management.services.employee_service import EmployeeService
from employee_management.services.salary_service import SalaryService
from employee_management.utils.formatter import format_value, render_table
from employee_management.utils.validators import validate_menu_choice


class EmployeeManagementApp:
    """Menu-driven terminal application coordinating services and CLI menus."""

    def __init__(
        self,
        employee_service: EmployeeService,
        department_service: DepartmentService,
        salary_service: SalaryService,
        analytics_service: AnalyticsService,
        logger: logging.Logger | None = None,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self._emp_svc = employee_service
        self._dept_svc = department_service
        self._sal_svc = salary_service
        self._analytics_svc = analytics_service
        self._logger = logger or logging.getLogger(__name__)
        self._input = input_fn
        self._print = output_fn

    def _prompt(self, label: str, default: str | None = None) -> str:
        """Read input with optional default hint."""
        suffix = f" [{default}]" if default is not None else ""
        raw = self._input(f"  {label}{suffix}: ").strip()
        if not raw and default is not None:
            return default
        return raw

    def _run_safely(self, action: Callable[[], None]) -> None:
        """Execute a menu action cleanly without crashing on validation or DB errors."""
        try:
            action()
        except EmployeeManagementError as exc:
            self._print(f"\n  [ERROR] {exc}")
            self._logger.warning("Handled domain/database error: %s", exc)
        except Exception as exc:
            self._print(f"\n  [UNEXPECTED ERROR] {exc}")
            self._logger.exception("Unhandled error in CLI action")

    def run(self) -> None:
        """Run main menu loop until user selects Exit."""
        self._print("\n" + "=" * 68)
        self._print("   EMPLOYEE MANAGEMENT & ANALYTICS SYSTEM (Python + MySQL 8)")
        self._print("=" * 68)

        while True:
            self._print("\nMAIN MENU")
            self._print("  1. Employee Management")
            self._print("  2. Department Management")
            self._print("  3. Salary Management")
            self._print("  4. Analytics & Reports")
            self._print("  5. Database Information")
            self._print("  6. Exit")

            try:
                choice = validate_menu_choice(self._input("\nSelect option (1-6): "), {"1", "2", "3", "4", "5", "6"})
            except EmployeeManagementError as exc:
                self._print(f"  [ERROR] {exc}")
                continue

            if choice == "1":
                self._employee_menu()
            elif choice == "2":
                self._department_menu()
            elif choice == "3":
                self._salary_menu()
            elif choice == "4":
                self._analytics_menu()
            elif choice == "5":
                self._database_info_menu()
            elif choice == "6":
                self._print("\nThank you for using Employee Management & Analytics System. Goodbye!")
                break

    # ------------------------------------------------------------------
    # 1. Employee Management Menu
    # ------------------------------------------------------------------
    def _employee_menu(self) -> None:
        while True:
            self._print("\n--- EMPLOYEE MANAGEMENT ---")
            self._print("  1. Add Employee")
            self._print("  2. View All Employees (Directory with Dept, Manager & Salary)")
            self._print("  3. Search Employee (by ID, Name, or Department)")
            self._print("  4. Update Employee Details")
            self._print("  5. Change Employee Department")
            self._print("  6. Deactivate Employee")
            self._print("  7. Back to Main Menu")

            try:
                choice = validate_menu_choice(self._input("Select option (1-7): "), {str(i) for i in range(1, 8)})
            except EmployeeManagementError as exc:
                self._print(f"  [ERROR] {exc}")
                continue

            if choice == "1":
                self._run_safely(self._handle_add_employee)
            elif choice == "2":
                self._run_safely(self._handle_view_employees)
            elif choice == "3":
                self._run_safely(self._handle_search_employee)
            elif choice == "4":
                self._run_safely(self._handle_update_employee)
            elif choice == "5":
                self._run_safely(self._handle_change_department)
            elif choice == "6":
                self._run_safely(self._handle_deactivate_employee)
            elif choice == "7":
                break

    def _handle_add_employee(self) -> None:
        self._print("\n[Add New Employee]")
        first_name = self._prompt("First Name")
        last_name = self._prompt("Last Name")
        email = self._prompt("Email")
        phone = self._prompt("Phone (optional)", default="")
        job_title = self._prompt("Job Title")
        dept_id = self._prompt("Department ID")
        manager_id = self._prompt("Manager ID (optional, leave blank if none)", default="")
        hire_date = self._prompt("Hire Date (YYYY-MM-DD)")

        created = self._emp_svc.add_employee(
            first_name=first_name,
            last_name=last_name,
            email=email,
            job_title=job_title,
            department_id=dept_id,
            hire_date=hire_date,
            phone=phone or None,
            manager_id=manager_id or None,
        )
        self._print(f"\n  [SUCCESS] Employee created with ID {created['employee_id']}.")
        self._print(render_table([created], [
            ("employee_id", "ID"),
            ("full_name", "Full Name"),
            ("email", "Email"),
            ("job_title", "Job Title"),
            ("department_name", "Department"),
            ("manager_name", "Manager"),
            ("employment_status", "Status"),
        ]))

    def _handle_view_employees(self) -> None:
        only_active = self._prompt("Show ACTIVE employees only? (y/n)", default="n").lower() == "y"
        rows = self._emp_svc.list_employees(active_only=only_active)
        self._print("\n[Employee Directory]")
        self._print(render_table(rows, [
            ("employee_id", "ID"),
            ("full_name", "Name"),
            ("job_title", "Job Title"),
            ("department_name", "Department"),
            ("manager_name", "Manager"),
            ("hire_date", "Hire Date"),
            ("employment_status", "Status") if not only_active else ("department_location", "Location"),
            ("current_salary", "Salary"),
        ]))

    def _handle_search_employee(self) -> None:
        self._print("\n[Search Employees]")
        self._print("  a. Search by Employee ID (Full Details)")
        self._print("  b. Search by Name")
        self._print("  c. Search by Department ID")
        mode = self._input("Choose search method (a/b/c): ").strip().lower()

        if mode == "a":
            emp_id = self._prompt("Employee ID")
            emp = self._emp_svc.get_employee_details(emp_id)
            self._print(render_table([emp], [
                ("employee_id", "ID"),
                ("full_name", "Full Name"),
                ("email", "Email"),
                ("phone", "Phone"),
                ("job_title", "Job Title"),
                ("department_name", "Department"),
                ("manager_name", "Manager"),
                ("hire_date", "Hire Date"),
                ("employment_status", "Status"),
                ("current_salary", "Current Salary"),
            ]))
        elif mode == "b":
            query = self._prompt("Enter full or partial name")
            rows = self._emp_svc.search_by_name(query)
            self._print(render_table(rows, [
                ("employee_id", "ID"),
                ("full_name", "Name"),
                ("email", "Email"),
                ("department_name", "Department"),
                ("job_title", "Title"),
                ("employment_status", "Status"),
            ]))
        elif mode == "c":
            dept_id = self._prompt("Department ID")
            rows = self._emp_svc.search_by_department(dept_id)
            self._print(render_table(rows, [
                ("employee_id", "ID"),
                ("full_name", "Name"),
                ("job_title", "Title"),
                ("manager_name", "Manager"),
                ("employment_status", "Status"),
                ("current_salary", "Salary"),
            ]))
        else:
            self._print("  [ERROR] Invalid search option. Choose a, b, or c.")

    def _handle_update_employee(self) -> None:
        emp_id = self._prompt("Employee ID to update")
        current = self._emp_svc.get_employee(emp_id)
        self._print("  Leave blank to keep existing value:")
        first_name = self._prompt("First Name", default=current["first_name"])
        last_name = self._prompt("Last Name", default=current["last_name"])
        email = self._prompt("Email", default=current["email"])
        phone = self._prompt("Phone", default=current.get("phone") or "")
        job_title = self._prompt("Job Title", default=current["job_title"])
        mgr_default = str(current["manager_id"]) if current.get("manager_id") else ""
        manager_id = self._prompt("Manager ID (or 'none' to clear)", default=mgr_default)

        resolved_mgr = None if manager_id.lower() in ("", "none") else manager_id
        updated = self._emp_svc.update_employee(
            emp_id, first_name, last_name, email, job_title, phone or None, resolved_mgr
        )
        self._print(f"\n  [SUCCESS] Updated Employee ID {updated['employee_id']}.")

    def _handle_change_department(self) -> None:
        emp_id = self._prompt("Employee ID")
        dept_id = self._prompt("New Department ID")
        updated = self._emp_svc.change_department(emp_id, dept_id)
        self._print(
            f"\n  [SUCCESS] Employee {updated['full_name']} moved to {updated['department_name']}."
        )

    def _handle_deactivate_employee(self) -> None:
        emp_id = self._prompt("Employee ID to deactivate")
        deactivated = self._emp_svc.deactivate_employee(emp_id)
        self._print(
            f"\n  [SUCCESS] Employee {deactivated['full_name']} marked as {deactivated['employment_status']}."
        )

    # ------------------------------------------------------------------
    # 2. Department Management Menu
    # ------------------------------------------------------------------
    def _department_menu(self) -> None:
        while True:
            self._print("\n--- DEPARTMENT MANAGEMENT ---")
            self._print("  1. Add Department")
            self._print("  2. View Departments & Headcounts")
            self._print("  3. View Department Employees")
            self._print("  4. Update Department")
            self._print("  5. Delete Empty Department")
            self._print("  6. Back to Main Menu")

            try:
                choice = validate_menu_choice(self._input("Select option (1-6): "), {str(i) for i in range(1, 7)})
            except EmployeeManagementError as exc:
                self._print(f"  [ERROR] {exc}")
                continue

            if choice == "1":
                self._run_safely(self._handle_add_department)
            elif choice == "2":
                self._run_safely(self._handle_view_departments)
            elif choice == "3":
                self._run_safely(self._handle_view_department_employees)
            elif choice == "4":
                self._run_safely(self._handle_update_department)
            elif choice == "5":
                self._run_safely(self._handle_delete_department)
            elif choice == "6":
                break

    def _handle_add_department(self) -> None:
        name = self._prompt("Department Name")
        location = self._prompt("Location", default="Headquarters")
        dept = self._dept_svc.add_department(name, location)
        self._print(f"\n  [SUCCESS] Department '{dept['department_name']}' created (ID {dept['department_id']}).")

    def _handle_view_departments(self) -> None:
        rows = self._dept_svc.get_department_headcounts()
        self._print("\n[Departments & Total Employee Counts (LEFT JOIN)]")
        self._print(render_table(rows, [
            ("department_id", "ID"),
            ("department_name", "Department Name"),
            ("location", "Location"),
            ("employee_count", "Employees"),
        ]))

    def _handle_view_department_employees(self) -> None:
        dept_id = self._prompt("Department ID")
        dept = self._dept_svc.get_department(dept_id)
        rows = self._dept_svc.list_department_employees(dept_id)
        self._print(f"\n[Employees in {dept['department_name']} ({dept['location']})]")
        self._print(render_table(rows, [
            ("employee_id", "ID"),
            ("full_name", "Name"),
            ("job_title", "Job Title"),
            ("manager_name", "Manager"),
            ("employment_status", "Status"),
            ("current_salary", "Salary"),
        ]))

    def _handle_update_department(self) -> None:
        dept_id = self._prompt("Department ID to update")
        current = self._dept_svc.get_department(dept_id)
        name = self._prompt("Department Name", default=current["department_name"])
        location = self._prompt("Location", default=current["location"])
        updated = self._dept_svc.update_department(dept_id, name, location)
        self._print(f"\n  [SUCCESS] Department ID {updated['department_id']} updated.")

    def _handle_delete_department(self) -> None:
        dept_id = self._prompt("Department ID to delete (must have 0 employees)")
        self._dept_svc.delete_department(dept_id)
        self._print(f"\n  [SUCCESS] Empty department ID {dept_id} deleted.")

    # ------------------------------------------------------------------
    # 3. Salary Management Menu
    # ------------------------------------------------------------------
    def _salary_menu(self) -> None:
        while True:
            self._print("\n--- SALARY MANAGEMENT ---")
            self._print("  1. Add Initial Salary")
            self._print("  2. Update Salary (Atomic Transaction)")
            self._print("  3. View Current Salary")
            self._print("  4. View Complete Salary & Increment History")
            self._print("  5. Back to Main Menu")

            try:
                choice = validate_menu_choice(self._input("Select option (1-5): "), {str(i) for i in range(1, 6)})
            except EmployeeManagementError as exc:
                self._print(f"  [ERROR] {exc}")
                continue

            if choice == "1":
                self._run_safely(self._handle_add_initial_salary)
            elif choice == "2":
                self._run_safely(self._handle_update_salary)
            elif choice == "3":
                self._run_safely(self._handle_view_current_salary)
            elif choice == "4":
                self._run_safely(self._handle_view_salary_history)
            elif choice == "5":
                break

    def _handle_add_initial_salary(self) -> None:
        emp_id = self._prompt("Employee ID")
        amount = self._prompt("Initial Salary Amount (DECIMAL)")
        eff_date = self._prompt("Effective Start Date (YYYY-MM-DD)")
        created = self._sal_svc.add_initial_salary(emp_id, amount, eff_date)
        self._print(
            f"\n  [SUCCESS] Initial salary {format_value(created['salary_amount'])} "
            f"recorded for {created['full_name']}."
        )

    def _handle_update_salary(self) -> None:
        emp_id = self._prompt("Employee ID")
        new_amount = self._prompt("New Salary Amount (DECIMAL)")
        eff_date = self._prompt("New Effective Date (YYYY-MM-DD)")
        updated = self._sal_svc.update_salary(emp_id, new_amount, eff_date)
        self._print(
            f"\n  [SUCCESS] Salary updated atomically to {format_value(updated['salary_amount'])} "
            f"for {updated['full_name']} (effective {updated['effective_from']})."
        )

    def _handle_view_current_salary(self) -> None:
        emp_id = self._prompt("Employee ID")
        sal = self._sal_svc.get_current_salary(emp_id)
        self._print(render_table([sal], [
            ("salary_id", "Salary ID"),
            ("employee_id", "Emp ID"),
            ("full_name", "Employee"),
            ("salary_amount", "Current Salary"),
            ("effective_from", "Effective From"),
        ]))

    def _handle_view_salary_history(self) -> None:
        emp_id = self._prompt("Employee ID")
        history = self._sal_svc.get_salary_history(emp_id)
        increments = self._sal_svc.get_increment_history(emp_id)
        self._print("\n[Salary Timeline]")
        self._print(render_table(history, [
            ("salary_id", "Salary ID"),
            ("salary_amount", "Amount"),
            ("effective_from", "From"),
            ("effective_to", "To"),
            ("record_state", "State"),
        ]))
        self._print("\n[Salary Increment Analysis]")
        self._print(render_table(increments, [
            ("effective_from", "Effective Date"),
            ("previous_salary", "Previous"),
            ("new_salary", "New"),
            ("increment_amount", "Increment"),
            ("increment_percent", "% Change"),
        ]))

    # ------------------------------------------------------------------
    # 4. Analytics & Reports Menu
    # ------------------------------------------------------------------
    def _analytics_menu(self) -> None:
        while True:
            self._print("\n--- ANALYTICS & REPORTS (MySQL Queries) ---")
            self._print("  1. Employee Statistics (Counts, Job Titles, No Manager)")
            self._print("  2. Department Statistics (Counts & Above-Avg Headcount)")
            self._print("  3. Salary Analytics (Company Avg, Total Expense, Highest & Lowest)")
            self._print("  4. Top Paid Employees (Top 5)")
            self._print("  5. Employees Above Average Salary")
            self._print("  6. Department Salary Comparison (Above Dept Avg)")
            self._print("  7. Recent Hires (Current Year)")
            self._print("  8. Back to Main Menu")

            try:
                choice = validate_menu_choice(self._input("Select option (1-8): "), {str(i) for i in range(1, 9)})
            except EmployeeManagementError as exc:
                self._print(f"  [ERROR] {exc}")
                continue

            if choice == "1":
                self._run_safely(self._handle_employee_stats)
            elif choice == "2":
                self._run_safely(self._handle_department_stats)
            elif choice == "3":
                self._run_safely(self._handle_salary_analytics)
            elif choice == "4":
                self._run_safely(self._handle_top_paid)
            elif choice == "5":
                self._run_safely(self._handle_above_company_avg)
            elif choice == "6":
                self._run_safely(self._handle_above_dept_avg)
            elif choice == "7":
                self._run_safely(self._handle_recent_hires)
            elif choice == "8":
                break

    def _handle_employee_stats(self) -> None:
        counts = self._analytics_svc.get_employee_status_counts()
        self._print("\n[1-3. Workforce Totals]")
        self._print(render_table([counts], [
            ("total_employees", "Total Employees"),
            ("active_employees", "Active Employees"),
            ("inactive_employees", "Inactive Employees"),
        ]))
        self._print("\n[13. Employees Grouped by Job Title]")
        self._print(render_table(self._analytics_svc.get_employees_by_job_title(), [
            ("job_title", "Job Title"),
            ("employee_count", "Employees"),
            ("avg_salary", "Average Salary"),
        ]))
        self._print("\n[15. Employees With No Assigned Manager (IS NULL)]")
        self._print(render_table(self._analytics_svc.get_employees_without_manager(), [
            ("employee_id", "ID"),
            ("full_name", "Full Name"),
            ("department_name", "Department"),
            ("job_title", "Job Title"),
            ("employment_status", "Status"),
        ]))

    def _handle_department_stats(self) -> None:
        self._print("\n[4-5. Department Summary (v_department_salary_summary View)]")
        self._print(render_table(self._analytics_svc.get_department_summary(), [
            ("department_id", "ID"),
            ("department_name", "Department"),
            ("location", "Location"),
            ("employee_count", "Employees"),
            ("avg_salary", "Avg Salary"),
            ("min_salary", "Min Salary"),
            ("max_salary", "Max Salary"),
        ]))
        self._print("\n[Departments Exceeding Average Headcount (Subquery + HAVING)]")
        self._print(render_table(self._analytics_svc.get_departments_above_avg_headcount(), [
            ("department_id", "ID"),
            ("department_name", "Department"),
            ("employee_count", "Headcount"),
        ]))

    def _handle_salary_analytics(self) -> None:
        data = self._analytics_svc.get_salary_analytics_overview()
        self._print("\n[6-9. Company Compensation Summary]")
        self._print(render_table([data["summary"]], [
            ("salaried_count", "Salaried Staff"),
            ("company_avg_salary", "Company Avg Salary"),
            ("total_current_salary_expense", "Total Payroll Expense"),
            ("min_salary", "Minimum Salary"),
            ("max_salary", "Maximum Salary"),
        ]))
        self._print("\n[Highest-Paid Employee(s)]")
        self._print(render_table(data["highest_paid"], [
            ("employee_id", "ID"),
            ("full_name", "Name"),
            ("department_name", "Department"),
            ("job_title", "Title"),
            ("salary_amount", "Salary"),
        ]))
        self._print("\n[Lowest-Paid Employee(s)]")
        self._print(render_table(data["lowest_paid"], [
            ("employee_id", "ID"),
            ("full_name", "Name"),
            ("department_name", "Department"),
            ("job_title", "Title"),
            ("salary_amount", "Salary"),
        ]))

    def _handle_top_paid(self) -> None:
        self._print("\n[14. Top 5 Highest-Paid Employees]")
        self._print(render_table(self._analytics_svc.get_top_paid_employees(5), [
            ("employee_id", "ID"),
            ("full_name", "Name"),
            ("department_name", "Department"),
            ("job_title", "Title"),
            ("salary_amount", "Salary"),
        ]))

    def _handle_above_company_avg(self) -> None:
        self._print("\n[10. Employees Earning Above Company Average Salary (Subquery)]")
        self._print(render_table(self._analytics_svc.get_employees_above_company_average(), [
            ("employee_id", "ID"),
            ("full_name", "Name"),
            ("department_name", "Department"),
            ("job_title", "Title"),
            ("salary_amount", "Salary"),
        ]))

    def _handle_above_dept_avg(self) -> None:
        self._print("\n[11. Employees Earning Above Their Department Average (Correlated Subquery)]")
        self._print(render_table(self._analytics_svc.get_employees_above_department_average(), [
            ("employee_id", "ID"),
            ("full_name", "Name"),
            ("department_name", "Department"),
            ("salary_amount", "Employee Salary"),
            ("department_avg_salary", "Dept Average"),
        ]))

    def _handle_recent_hires(self) -> None:
        self._print("\n[12. Employees Hired in Current Year]")
        self._print(render_table(self._analytics_svc.get_recent_hires_current_year(), [
            ("employee_id", "ID"),
            ("full_name", "Name"),
            ("department_name", "Department"),
            ("job_title", "Title"),
            ("hire_date", "Hire Date"),
            ("days_since_hire", "Tenure Days"),
        ]))

    # ------------------------------------------------------------------
    # 5. Database Information Menu
    # ------------------------------------------------------------------
    def _database_info_menu(self) -> None:
        while True:
            self._print("\n--- DATABASE INFORMATION ---")
            self._print("  1. Display Tables")
            self._print("  2. Display Views")
            self._print("  3. Display Indexes & Query EXPLAIN Plan")
            self._print("  4. Back to Main Menu")

            try:
                choice = validate_menu_choice(self._input("Select option (1-4): "), {"1", "2", "3", "4"})
            except EmployeeManagementError as exc:
                self._print(f"  [ERROR] {exc}")
                continue

            if choice == "1":
                self._run_safely(lambda: self._print(render_table(
                    self._analytics_svc.list_database_tables(),
                    [("table_name", "Table"), ("engine", "Engine"), ("approx_rows", "Approx Rows")],
                )))
            elif choice == "2":
                self._run_safely(lambda: self._print(render_table(
                    self._analytics_svc.list_database_views(),
                    [("view_name", "View Name"), ("is_updatable", "Updatable")],
                )))
            elif choice == "3":
                def _show_indexes_and_explain() -> None:
                    self._print("\n[INFORMATION_SCHEMA Indexes]")
                    self._print(render_table(self._analytics_svc.list_database_indexes(), [
                        ("table_name", "Table"),
                        ("index_name", "Index Name"),
                        ("column_name", "Column"),
                        ("non_unique", "Non-Unique"),
                    ]))
                    self._print("\n[SHOW INDEX FROM employees]")
                    self._print(render_table(self._analytics_svc.show_table_indexes("employees"), [
                        ("Key_name", "Key Name"),
                        ("Column_name", "Column"),
                        ("Non_unique", "Non-Unique"),
                        ("Index_type", "Type"),
                    ]))
                    self._print("\n[EXPLAIN Plan: Indexed Department + Active Status Join]")
                    self._print(render_table(self._analytics_svc.explain_sample_query()))

                self._run_safely(_show_indexes_and_explain)
            elif choice == "4":
                break
