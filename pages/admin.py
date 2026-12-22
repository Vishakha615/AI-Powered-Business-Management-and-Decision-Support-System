
import streamlit as st
import pandas as pd

from utils.helpers import get_table_data
from database.db_connection import get_connection

from pages.manage_employees import manage_employees_page
from pages.manage_suppliers import manage_suppliers_page
from pages.products import products_page
from pages.sales import sales_page
from pages.inventory import inventory_page
from pages.revenue import revenue_page
from pages.expenses import expenses_page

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
        "Manager Management",
        "Products Management",
        "Sales Management",
        "Inventory Management",
        "Employees Management",
        "Suppliers Management",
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


# Pending Manager Approvals
elif section == "Pending Approvals":

    st.header("Pending Manager Approvals")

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
                AND LOWER(role) = 'manager'
                ORDER BY created_at DESC
            """)

            pending_users = cursor.fetchall()

            st.metric("Pending Manager Accounts", len(pending_users))

            if not pending_users:

                st.success("No pending Manager accounts.")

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
                                    AND LOWER(role) = 'manager'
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
                                    AND LOWER(role) = 'manager'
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


# Manager Management
elif section == "Manager Management":

    st.header("Manager Management")

    connection = None
    cursor = None

    try:

        connection = get_connection()

        if connection is None:
            st.error("Database connection failed.")

        else:

            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT user_id, username, email, account_status, created_at
                FROM users
                WHERE LOWER(role) = 'manager'
                ORDER BY created_at DESC
            """)

            managers = cursor.fetchall()

            if not managers:

                st.info("No Manager accounts found.")

            else:

                manager_df = pd.DataFrame(managers)

                total = len(manager_df)

                active = (
                    manager_df["account_status"].astype(str).str.lower()
                    == "approved"
                ).sum()

                inactive = (
                    manager_df["account_status"].astype(str).str.lower()
                    == "inactive"
                ).sum()

                col1, col2, col3 = st.columns(3)

                col1.metric("Total Managers", total)
                col2.metric("Active Managers", int(active))
                col3.metric("Inactive Managers", int(inactive))

                st.divider()

                st.subheader("All Manager Accounts")

                st.dataframe(
                    manager_df,
                    use_container_width=True,
                    hide_index=True
                )

                manager_options = {
                    f"{manager['username']} (ID: {manager['user_id']})":
                    manager["user_id"]
                    for manager in managers
                }

                selected_manager = st.selectbox(
                    "Select a Manager",
                    list(manager_options.keys())
                )

                selected_id = manager_options[selected_manager]

                selected_data = next(
                    manager for manager in managers
                    if manager["user_id"] == selected_id
                )

                st.divider()

                st.subheader("Edit Manager Details")

                with st.form("edit_manager_form"):

                    new_username = st.text_input(
                        "Username",
                        value=selected_data["username"]
                    )

                    new_email = st.text_input(
                        "Email",
                        value=selected_data["email"] or ""
                    )

                    update_manager = st.form_submit_button(
                        "Update Manager Details",
                        type="primary"
                    )

                    if update_manager:

                        if not new_username.strip():

                            st.error("Username cannot be empty.")

                        elif new_email.strip() and "@" not in new_email:

                            st.error("Please enter a valid email address.")

                        else:

                            try:

                                cursor.execute("""
                                    UPDATE users
                                    SET username = %s,
                                        email = %s
                                    WHERE user_id = %s
                                    AND LOWER(role) = 'manager'
                                """, (
                                    new_username.strip(),
                                    new_email.strip() or None,
                                    selected_id
                                ))

                                connection.commit()

                                st.success(
                                    "Manager details updated successfully."
                                )

                                st.rerun()

                            except Exception as error:

                                connection.rollback()

                                st.error(
                                    "Unable to update Manager details. "
                                    "Username or email may already exist."
                                )

                                print("Manager update error:", error)

                st.divider()

                st.subheader("Manager Account Status")

                current_status = selected_data["account_status"]

                st.write(f"Current Status: **{current_status}**")

                if current_status.lower() == "approved":

                    if st.button("Deactivate Manager"):

                        cursor.execute("""
                            UPDATE users
                            SET account_status = 'Inactive'
                            WHERE user_id = %s
                            AND LOWER(role) = 'manager'
                            AND account_status = 'Approved'
                        """, (selected_id,))

                        connection.commit()

                        st.success("Manager account deactivated.")
                        st.rerun()

                elif current_status.lower() == "inactive":

                    if st.button("Reactivate Manager"):

                        cursor.execute("""
                            UPDATE users
                            SET account_status = 'Approved'
                            WHERE user_id = %s
                            AND LOWER(role) = 'manager'
                            AND account_status = 'Inactive'
                        """, (selected_id,))

                        connection.commit()

                        st.success("Manager account reactivated.")
                        st.rerun()

                else:

                    st.info(
                        "Pending and rejected accounts are managed "
                        "through Pending Approvals."
                    )

                # Admin-only Manager Deletion
                st.divider()

                st.subheader("Delete Manager")

                st.warning(
                    "This permanently deletes the selected Manager account."
                )

                confirm_manager_delete = st.checkbox(
                    "I confirm that I want to permanently delete this Manager.",
                    key=f"confirm_manager_delete_{selected_id}"
                )

                if st.button(
                    "Delete Manager Permanently",
                    type="primary",
                    disabled=not confirm_manager_delete
                ):

                    cursor.execute("""
                        DELETE FROM users
                        WHERE user_id = %s
                        AND LOWER(role) = 'manager'
                    """, (selected_id,))

                    if cursor.rowcount > 0:

                        connection.commit()

                        st.success("Manager account deleted successfully.")
                        st.rerun()

                    else:

                        connection.rollback()
                        st.error("Manager account could not be deleted.")

    except Exception as error:

        if connection:
            connection.rollback()

        st.error("Unable to manage Manager accounts.")
        print("Manager management error:", error)

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# Products Management
elif section == "Products Management":
    products_page()


# Sales Management
elif section == "Sales Management":
    sales_page()


# Inventory Management
elif section == "Inventory Management":
    inventory_page()


# Employees Management
elif section == "Employees Management":

    manage_employees_page()


# Suppliers Management
elif section == "Suppliers Management":

    manage_suppliers_page()


# Revenue and Expenses
elif section == "Revenue & Expenses":

    st.header("Revenue & Expenses")

    # Revenue Management
    revenue_page()

    st.divider()

    # Expenses Section
    expenses_page()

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
