
import streamlit as st
import pandas as pd

from utils.helpers import get_table_data


# Main Page Configuration
st.set_page_config(
    page_title="VentureMind",
    page_icon="📈",
    layout="wide"
)


# Existing Dashboard
def dashboard_page():

    st.title("🚀 VentureMind")
    st.subheader("Business Intelligence & Analytics Platform")

    st.sidebar.title("Navigation")
    st.sidebar.success("Database Connected")

    st.divider()

    products = get_table_data("products")
    sales = get_table_data("sales")
    inventory = get_table_data("inventory")
    employees = get_table_data("employees")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Products", len(products))

    with col2:
        st.metric("Sales Records", len(sales))

    with col3:
        st.metric("Inventory Records", len(inventory))

    with col4:
        st.metric("Employees", len(employees))

    st.divider()

    st.subheader("Product Data")

    if not products.empty:
        st.dataframe(products, use_container_width=True)
    else:
        st.warning("No product records found.")

    st.subheader("Sales Data")

    if not sales.empty:
        st.dataframe(sales, use_container_width=True)
    else:
        st.warning("No sales records found.")


# Application Pages

login_page = st.Page(
    "pages/login.py",
    title="Login",
    icon="🔐",
    default=True
)

register_page = st.Page(
    "pages/register.py",
    title="Registration",
    icon="📝"
)

dashboard = st.Page(
    dashboard_page,
    title="Dashboard",
    icon="📊"
)

admin_page = st.Page(
    "pages/admin.py",
    title="Admin Dashboard",
    icon="🛡️"
)

manager_page = st.Page(
    "pages/manager.py",
    title="Manager Dashboard",
    icon="📊"
)

# NEW: Employee Dashboard
employee_page = st.Page(
    "pages/employee.py",
    title="Employee Dashboard",
    icon="👨‍💼"
)

# NEW: Supplier Dashboard
supplier_page = st.Page(
    "pages/supplier.py",
    title="Supplier Dashboard",
    icon="🏭"
)


navigation = st.navigation(
    [
        login_page,
        register_page,
        dashboard,
        admin_page,
        manager_page,
        employee_page,
        supplier_page
    ],
    position="hidden"
)


pages = {
    "Manager": [
        st.Page("pages/manager.py", title="Manager Dashboard")
    ]
}

pg = st.navigation(pages)
pg.run()

navigation.run()

if st.sidebar.button("📊 Sales Prediction"):
    st.switch_page("pages/sales_prediction.py")
