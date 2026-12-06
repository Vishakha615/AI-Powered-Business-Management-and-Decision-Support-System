
import streamlit as st
import pandas as pd

from utils.helpers import get_table_data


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


# Manager Dashboard
st.title("📊 Manager Dashboard")

st.subheader(
    "VentureMind - Business Management and Decision Support System"
)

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
        "Products",
        "Sales",
        "Inventory",
        "Employees",
        "Suppliers",
        "Expenses",
        "Revenue"
    ]
)


# Dashboard Overview
if menu == "Dashboard Overview":

    st.header("Business Overview")

    products = get_table_data("products")
    sales = get_table_data("sales")
    inventory = get_table_data("inventory")
    employees = get_table_data("employees")
    suppliers = get_table_data("suppliers")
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
        st.metric("Total Employees", len(employees))

    st.divider()

    col5, col6, col7 = st.columns(3)

    with col5:
        st.metric("Total Suppliers", len(suppliers))

    with col6:
        st.metric("Expense Records", len(expenses))

    with col7:
        st.metric("Revenue Records", len(revenue))

    st.divider()

    st.subheader("Recent Sales Records")

    if not sales.empty:
        st.dataframe(
            sales.tail(10),
            use_container_width=True
        )
    else:
        st.info("No sales records found.")


# Products Section
elif menu == "Products":
    
    st.header("📦 Product Management")

    data = get_table_data("products")

    if not data.empty:
        st.dataframe(data, use_container_width=True)
    else:
        st.warning("No product records found.")


# Sales Section
elif menu == "Sales":
   
    st.header("💰 Sales Management")

    data = get_table_data("sales")

    if not data.empty:
        st.dataframe(data, use_container_width=True)
    else:
        st.warning("No sales records found.")


# Inventory Section
elif menu == "Inventory":

    st.header("📋 Inventory Management")

    data = get_table_data("inventory")

    if not data.empty:
        st.dataframe(data, use_container_width=True)
    else:
        st.warning("No inventory records found.")


# Employees Section
elif menu == "Employees":

    st.header("👥 Employee Management")

    data = get_table_data("employees")

    if not data.empty:
        st.dataframe(data, use_container_width=True)
    else:
        st.warning("No employee records found.")


# Suppliers Section
elif menu == "Suppliers":

    st.header("🚚 Supplier Management")

    data = get_table_data("suppliers")

    if not data.empty:
        st.dataframe(data, use_container_width=True)
    else:
        st.warning("No supplier records found.")


# Expenses Section
elif menu == "Expenses":

    st.header("💸 Expense Management")

    data = get_table_data("expenses")

    if not data.empty:
        st.dataframe(data, use_container_width=True)
    else:
        st.warning("No expense records found.")


# Revenue Section
elif menu == "Revenue":

    st.header("📈 Revenue Management")

    data = get_table_data("revenue")

    if not data.empty:
        st.dataframe(data, use_container_width=True)
    else:
        st.warning("No revenue records found.")


# Logout
st.sidebar.divider()

if st.sidebar.button("Logout", use_container_width=True):

    st.session_state["logged_in"] = False
    st.session_state.pop("username", None)
    st.session_state.pop("role", None)

    st.switch_page("pages/login.py")


# Footer
st.divider()

if st.sidebar.button("📊 Sales Prediction"):
    st.switch_page("pages/sales_prediction.py")

st.caption("© 2026 VentureMind. All Rights Reserved.")

