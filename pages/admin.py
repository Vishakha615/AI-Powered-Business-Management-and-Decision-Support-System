
import streamlit as st
import pandas as pd

from utils.helpers import get_table_data
from database.db_connection import get_connection


# Page Configuration
st.set_page_config(
    page_title="VentureMind - Admin Dashboard",
    page_icon="📊",
    layout="wide"
)


# Admin Access Check
if (
    not st.session_state.get("logged_in", False)
    or st.session_state.get("role", "").lower() != "admin"
):
    st.error("Access denied. Please log in as Admin.")
    st.stop()


# Project Branding
st.title("📈 VentureMind")
st.subheader("Admin Dashboard")

st.write(
    f"Welcome, **{st.session_state.get('username', 'Admin')}!**"
)

st.divider()


# Sidebar Navigation
st.sidebar.title("Admin Navigation")

section = st.sidebar.radio(
    "Select Section",
    [
        "Dashboard Overview",
        "User Management",
        "Pending Approvals",
        "Products Management",
        "Sales Management",
        "Inventory Management",
        "Employees Management",
        "Revenue & Expenses"
    ]
)


# Load Existing Database Tables
@st.cache_data(ttl=30)
def load_table(table_name):
    return get_table_data(table_name)


# Dashboard Overview
if section == "Dashboard Overview":

    st.header("Dashboard Overview")

    products = load_table("products")
    sales = load_table("sales")
    inventory = load_table("inventory")
    employees = load_table("employees")
    users = load_table("users")
    revenue = load_table("revenue")
    expenses = load_table("expenses")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Products", len(products))

    with col2:
        st.metric("Sales Records", len(sales))

    with col3:
        st.metric("Inventory Records", len(inventory))

    with col4:
        st.metric("Total Employees", len(employees))

    col5, col6, col7 = st.columns(3)

    with col5:
        st.metric("Registered Users", len(users))

    with col6:
        st.metric("Revenue Records", len(revenue))

    with col7:
        st.metric("Expense Records", len(expenses))

    st.divider()

    st.subheader("Recent Sales Records")

    if not sales.empty:
        st.dataframe(
            sales.tail(5),
            use_container_width=True
        )
    else:
        st.info("No sales records available.")


# User Management
elif section == "User Management":

    st.header("User Management")

    users = load_table("users")

    if not users.empty:
        st.dataframe(
            users,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No user records found.")


# Pending Approvals
elif section == "Pending Approvals":

    st.header("Pending Account Approvals")

    connection = None
    cursor = None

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
                ORDER BY created_at DESC
            """)

            pending_users = cursor.fetchall()

            st.metric("Pending Accounts", len(pending_users))

            if not pending_users:

                st.success("No pending accounts.")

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
                                key=f"approve_{user_id}",
                                type="primary",
                                use_container_width=True
                            ):

                                cursor.execute("""
                                    UPDATE users
                                    SET account_status = 'Approved'
                                    WHERE user_id = %s
                                    AND account_status = 'Pending'
                                """, (user_id,))

                                connection.commit()

                                st.success(
                                    f"{username} has been approved."
                                )

                                st.rerun()

                        with col2:

                            if st.button(
                                "Reject",
                                key=f"reject_{user_id}",
                                use_container_width=True
                            ):

                                cursor.execute("""
                                    UPDATE users
                                    SET account_status = 'Rejected'
                                    WHERE user_id = %s
                                    AND account_status = 'Pending'
                                """, (user_id,))

                                connection.commit()

                                st.warning(
                                    f"{username} has been rejected."
                                )

                                st.rerun()

    except Exception as error:

        if connection:
            connection.rollback()

        st.error("Unable to load pending accounts.")
        print("Approval error:", error)

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# Products Management
elif section == "Products Management":

    st.header("Products Management")

    products = load_table("products")

    if not products.empty:
        st.dataframe(
            products,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No product records found.")


# Sales Management
elif section == "Sales Management":

    st.header("Sales Management")

    sales = load_table("sales")

    if not sales.empty:
        st.dataframe(
            sales,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No sales records found.")


# Inventory Management
elif section == "Inventory Management":

    st.header("Inventory Management")

    inventory = load_table("inventory")

    if not inventory.empty:
        st.dataframe(
            inventory,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No inventory records found.")


# Employees Management
elif section == "Employees Management":

    st.header("Employees Management")

    employees = load_table("employees")

    if not employees.empty:
        st.dataframe(
            employees,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No employee records found.")


# Revenue and Expenses
elif section == "Revenue & Expenses":

    st.header("Revenue & Expenses")

    revenue = load_table("revenue")
    expenses = load_table("expenses")

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Revenue")

        if not revenue.empty:
            st.dataframe(
                revenue,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No revenue records found.")

    with col2:

        st.subheader("Expenses")

        if not expenses.empty:
            st.dataframe(
                expenses,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No expense records found.")


# Logout
st.divider()

if st.button("Logout"):

    st.session_state["logged_in"] = False
    st.session_state.pop("username", None)
    st.session_state.pop("role", None)

    st.switch_page("pages/login.py")


# Footer
st.divider()

st.caption("© 2026 VentureMind. All Rights Reserved.")
