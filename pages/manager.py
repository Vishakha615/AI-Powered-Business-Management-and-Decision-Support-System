
import streamlit as st
import pandas as pd

from utils.helpers import get_table_data
from database.db_connection import get_connection

from pages.sales import sales_page
from pages.demand import demand_page
from pages.expenses import expenses_page
from pages.inventory import inventory_page
from pages.products import products_page
from pages.revenue import revenue_page

# Employee and Supplier Management Pages
from pages.manage_employees import manage_employees_page
from pages.manage_suppliers import manage_suppliers_page


# Page Configuration
st.set_page_config(
    page_title="VentureMind - Manager Dashboard",
    page_icon="📊",
    layout="wide"
)


# Check Manager Login
if not st.session_state.get("logged_in", False):
    st.warning("Please log in to access the Manager Dashboard.")
    st.switch_page("pages/login.py")
    st.stop()

if st.session_state.get("role", "").lower() != "manager":
    st.error("Access denied. This page is only for Managers.")
    st.stop()


# Fetch only approved Employee or Supplier records
def get_approved_records(table_name):

    allowed_tables = {
        "employees": "employee_id",
        "suppliers": "supplier_id"
    }

    if table_name not in allowed_tables:
        raise ValueError("Invalid table name")

    connection = None
    cursor = None

    try:
        connection = get_connection()

        if connection is None:
            return pd.DataFrame()

        cursor = connection.cursor()

        cursor.execute(f"""
            SELECT profile.*
            FROM `{table_name}` AS profile
            INNER JOIN users AS account
                ON profile.user_id = account.user_id
            WHERE LOWER(account.account_status) = 'approved'
        """)

        records = cursor.fetchall()
        columns = [column[0] for column in cursor.description]

        return pd.DataFrame(records, columns=columns)

    except Exception as error:
        st.error(f"Unable to load {table_name} records.")
        print(f"{table_name} database error:", error)
        return pd.DataFrame()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# Approve or reject Employee/Supplier account
def update_registration_status(user_id, new_status):

    connection = None
    cursor = None

    try:
        connection = get_connection()

        if connection is None:
            return False, "Database connection failed."

        cursor = connection.cursor()

        cursor.execute("""
            UPDATE users
            SET account_status = %s
            WHERE user_id = %s
              AND account_status = 'Pending'
              AND LOWER(role) IN ('employee', 'supplier')
        """, (new_status, user_id))

        if cursor.rowcount == 0:
            connection.rollback()
            return False, "This request is no longer pending."

        connection.commit()
        return True, f"Account {new_status.lower()} successfully."

    except Exception as error:
        if connection:
            connection.rollback()

        print("Approval update error:", error)
        return False, "Unable to update account status."

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# Manager Dashboard
st.title("📊 Manager Dashboard")
st.subheader("VentureMind - Business Management and Decision Support System")

st.write(
    f"Welcome, {st.session_state.get('username', 'Manager')}!"
)

st.divider()


# Sidebar Navigation
st.sidebar.title("Manager Navigation")

menu = st.sidebar.radio(
    "Select Section",
    [
        "Dashboard Overview",
        "Sales",
        "Demand",
        "Expenses",
        "Inventory",
        "Products",
        "Employees",
        "Suppliers",
        "Pending Approvals",
        "Revenue"
    ]
)


# Dashboard Overview
if menu == "Dashboard Overview":

    st.header("Business Overview")

    products = get_table_data("products")
    sales = get_table_data("sales")
    inventory = get_table_data("inventory")
    employees = get_approved_records("employees")
    suppliers = get_approved_records("suppliers")
    expenses = get_table_data("expenses")
    revenue = get_table_data("revenue")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Products", len(products))

    with col2:
        st.metric("Sales Records", len(sales))

    with col3:
        st.metric("Inventory Records", len(inventory))

    with col4:
        st.metric("Approved Employees", len(employees))

    st.divider()

    col5, col6, col7 = st.columns(3)

    with col5:
        st.metric("Approved Suppliers", len(suppliers))

    with col6:
        st.metric("Expense Records", len(expenses))

    with col7:
        st.metric("Revenue Records", len(revenue))

    st.divider()

    st.subheader("Recent Sales Records")

    if not sales.empty:
        st.dataframe(sales.tail(10), use_container_width=True)
    else:
        st.info("No sales records found.")


# Sales Section
elif menu == "Sales":
    sales_page()


# Demand Section
elif menu == "Demand":
    demand_page()


# Expenses Section
elif menu == "Expenses":
    expenses_page()


# Inventory Section
elif menu == "Inventory":
    inventory_page()


# Products Section
elif menu == "Products":
    products_page()


# Employee Management Section
elif menu == "Employees":
    manage_employees_page()


# Supplier Management Section
elif menu == "Suppliers":
    manage_suppliers_page()


# Pending Employee and Supplier Approvals
elif menu == "Pending Approvals":

    st.header("Employee and Supplier Approval Requests")

    connection = None
    cursor = None
    pending_users = []

    try:
        connection = get_connection()

        if connection is None:
            st.error("Database connection failed.")

        else:
            cursor = connection.cursor()

            cursor.execute("""
                SELECT user_id, username, email, role, account_status
                FROM users
                WHERE account_status = 'Pending'
                  AND LOWER(role) IN ('employee', 'supplier')
                ORDER BY created_at DESC
            """)

            pending_users = cursor.fetchall()

    except Exception as error:
        st.error("Unable to load pending approval requests.")
        print("Pending approval error:", error)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    st.metric("Pending Requests", len(pending_users))

    if not pending_users:
        st.success("There are no pending Employee or Supplier requests.")

    else:
        for user in pending_users:

            user_id = user[0]
            username = user[1]
            email = user[2]
            role = user[3]
            status = user[4]

            with st.container(border=True):

                st.write(f"**Username:** {username}")
                st.write(f"**Email:** {email}")
                st.write(f"**Role:** {role.title()}")
                st.write(f"**Status:** {status}")

                col1, col2 = st.columns(2)

                with col1:
                    if st.button(
                        "Approve",
                        key=f"manager_approve_{user_id}",
                        type="primary",
                        use_container_width=True
                    ):

                        success, message = update_registration_status(
                            user_id,
                            "Approved"
                        )

                        if success:
                            st.success(message)
                        else:
                            st.error(message)

                        st.rerun()

                with col2:
                    if st.button(
                        "Reject",
                        key=f"manager_reject_{user_id}",
                        use_container_width=True
                    ):

                        success, message = update_registration_status(
                            user_id,
                            "Rejected"
                        )

                        if success:
                            st.warning(message)
                        else:
                            st.error(message)

                        st.rerun()


# Revenue Section
elif menu == "Revenue":
    revenue_page()


# Logout
st.sidebar.divider()

if st.sidebar.button("Logout", use_container_width=True):

    st.session_state["logged_in"] = False
    st.session_state.pop("username", None)
    st.session_state.pop("role", None)

    st.switch_page("pages/login.py")


# Footer
st.divider()
st.caption("© 2026 VentureMind. All Rights Reserved.")
