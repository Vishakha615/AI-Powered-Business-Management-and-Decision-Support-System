
import streamlit as st
import pandas as pd
from datetime import date
from database.db_connection import get_connection


def get_all_employees():

    connection = get_connection()

    if connection is None:
        return pd.DataFrame()

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                e.employee_id,
                e.employee_name,
                e.email,
                e.phone,
                e.department,
                e.designation,
                e.hire_date,
                e.user_id,
                u.username,
                u.account_status
            FROM employees e
            LEFT JOIN users u
                ON e.user_id = u.user_id
            ORDER BY e.employee_name
        """)

        employees = cursor.fetchall()

        return pd.DataFrame(employees)

    except Exception as error:
        st.error(f"Error fetching employees: {error}")
        return pd.DataFrame()

    finally:
        connection.close()


def update_employee_details(
    employee_id,
    user_id,
    employee_name,
    email,
    phone,
    department,
    designation,
    hire_date
):

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE employees
            SET employee_name = %s,
                email = %s,
                phone = %s,
                department = %s,
                designation = %s,
                hire_date = %s
            WHERE employee_id = %s
        """, (
            employee_name,
            email or None,
            phone or None,
            department or None,
            designation or None,
            hire_date,
            employee_id
        ))

        if user_id is not None:
            cursor.execute("""
                UPDATE users
                SET email = %s
                WHERE user_id = %s
                  AND LOWER(role) = 'employee'
            """, (email or None, user_id))

        connection.commit()
        return True

    except Exception as error:
        connection.rollback()
        st.error(f"Error updating employee: {error}")
        return False

    finally:
        connection.close()


def update_employee_status(user_id, new_status):

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE users
            SET account_status = %s
            WHERE user_id = %s
              AND LOWER(role) = 'employee'
              AND account_status IN ('Approved', 'Inactive')
        """, (new_status, user_id))

        if cursor.rowcount == 0:
            connection.rollback()
            return False

        connection.commit()
        return True

    except Exception as error:
        connection.rollback()
        st.error(f"Error updating account status: {error}")
        return False

    finally:
        connection.close()


# Admin-only permanent deletion
def delete_employee(employee_id, user_id):

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        # Delete the employee profile first
        cursor.execute("""
            DELETE FROM employees
            WHERE employee_id = %s
        """, (employee_id,))

        if cursor.rowcount == 0:
            connection.rollback()
            return False

        # Delete the linked login account, if available
        if user_id is not None:
            cursor.execute("""
                DELETE FROM users
                WHERE user_id = %s
                  AND LOWER(role) = 'employee'
            """, (user_id,))

            if cursor.rowcount == 0:
                connection.rollback()
                return False

        connection.commit()
        return True

    except Exception as error:
        connection.rollback()
        st.error(f"Error deleting employee: {error}")
        return False

    finally:
        connection.close()


def manage_employees_page():

    is_admin = (
        st.session_state.get("role", "").lower() == "admin"
    )

    st.title("👥 Employee Management")
    st.write("View, search, update and manage employee accounts.")

    employees_df = get_all_employees()

    if employees_df.empty:
        st.info("No employee records found.")
        return

    total_employees = len(employees_df)

    active_employees = (
        employees_df["account_status"].astype(str).str.lower() == "approved"
    ).sum()

    inactive_employees = (
        employees_df["account_status"].astype(str).str.lower() == "inactive"
    ).sum()

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Employees", total_employees)
    col2.metric("Active Employees", int(active_employees))
    col3.metric("Inactive Employees", int(inactive_employees))

    st.divider()

    st.subheader("Search and Filter Employees")

    search = st.text_input("Search by Employee ID or Name")

    departments = employees_df["department"].dropna().unique().tolist()

    department_filter = st.selectbox(
        "Filter by Department",
        ["All Departments"] + sorted(departments)
    )

    filtered_df = employees_df.copy()

    if search:
        filtered_df = filtered_df[
            filtered_df["employee_id"].astype(str).str.contains(
                search, case=False, na=False
            )
            |
            filtered_df["employee_name"].astype(str).str.contains(
                search, case=False, na=False
            )
        ]

    if department_filter != "All Departments":
        filtered_df = filtered_df[
            filtered_df["department"] == department_filter
        ]

    st.subheader("Employee Records")

    display_columns = [
        "employee_id",
        "employee_name",
        "email",
        "phone",
        "department",
        "designation",
        "account_status"
    ]

    st.dataframe(
        filtered_df[display_columns],
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    if filtered_df.empty:
        st.info("No employees match your search.")
        return

    employee_options = filtered_df["employee_id"].astype(str).tolist()

    selected_id = st.selectbox(
        "Select Employee ID",
        employee_options
    )

    employee = employees_df[
        employees_df["employee_id"].astype(str) == selected_id
    ].iloc[0]

    st.subheader("Edit Employee Details")

    with st.form("edit_employee_form"):

        employee_name = st.text_input(
            "Employee Name",
            value=str(employee["employee_name"] or "")
        )

        email = st.text_input(
            "Email",
            value="" if pd.isna(employee["email"]) else str(employee["email"])
        )

        phone = st.text_input(
            "Phone",
            value="" if pd.isna(employee["phone"]) else str(employee["phone"])
        )

        department = st.text_input(
            "Department",
            value="" if pd.isna(employee["department"]) else str(employee["department"])
        )

        designation = st.text_input(
            "Designation",
            value="" if pd.isna(employee["designation"]) else str(employee["designation"])
        )

        hire_date_value = employee["hire_date"]

        if pd.isna(hire_date_value):
            hire_date_value = date.today()
        elif hasattr(hire_date_value, "date"):
            hire_date_value = hire_date_value.date()

        hire_date = st.date_input(
            "Hire Date",
            value=hire_date_value
        )

        save_button = st.form_submit_button("Save Changes")

        if save_button:

            if not employee_name.strip():
                st.error("Employee name cannot be empty.")

            elif email.strip() and "@" not in email:
                st.error("Please enter a valid email address.")

            else:
                user_id = employee["user_id"]

                if pd.isna(user_id):
                    user_id = None
                else:
                    user_id = int(user_id)

                success = update_employee_details(
                    selected_id,
                    user_id,
                    employee_name.strip(),
                    email.strip(),
                    phone.strip(),
                    department.strip(),
                    designation.strip(),
                    hire_date
                )

                if success:
                    st.success("Employee details updated successfully!")
                    st.rerun()

    st.divider()

    st.subheader("Employee Account Status")

    current_status = str(employee["account_status"])

    if pd.isna(employee["user_id"]):
        st.warning("This employee has no linked login account.")

    elif current_status.lower() == "approved":

        st.write("Account Status: Active")

        if st.button("Deactivate Employee Account"):
            success = update_employee_status(
                int(employee["user_id"]),
                "Inactive"
            )

            if success:
                st.success("Employee account deactivated successfully!")
                st.rerun()

    elif current_status.lower() == "inactive":

        st.write("Account Status: Inactive")

        if st.button("Reactivate Employee Account"):
            success = update_employee_status(
                int(employee["user_id"]),
                "Approved"
            )

            if success:
                st.success("Employee account reactivated successfully!")
                st.rerun()

    else:
        st.info(f"Current account status: {current_status}")

    # Permanent deletion is visible only to Admin
    if is_admin:

        st.divider()

        st.subheader("Delete Employee")

        st.warning(
            "Deleting an employee permanently removes their employee "
            "profile and linked login account, if available."
        )

        confirm_delete = st.checkbox(
            f"I confirm that I want to permanently delete employee {selected_id}.",
            key=f"confirm_delete_employee_{selected_id}"
        )

        if st.button(
            "Delete Employee Permanently",
            type="primary",
            disabled=not confirm_delete
        ):

            user_id = employee["user_id"]

            if pd.isna(user_id):
                user_id = None
            else:
                user_id = int(user_id)

            success = delete_employee(selected_id, user_id)

            if success:
                st.success("Employee and linked account deleted successfully!")
                st.rerun()
