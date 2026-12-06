
import streamlit as st
import pandas as pd

from utils.helpers import get_table_data
from ml.sales_prediction import predict_sales
from datetime import date


# Page Configuration
st.set_page_config(
    page_title="BizMind - Manager Dashboard",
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
st.title("📊 BizMind - Manager Dashboard")

st.subheader(
    "AI Business Management and Decision Support System"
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
        "Sales Prediction",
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


# Sales Prediction Section
elif menu == "Sales Prediction":

    st.header("🔮 AI Sales Prediction")

    st.write(
        "Enter product details to estimate the sales amount "
        "using the trained BizMind Machine Learning Model."
    )

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        product_id = st.text_input(
            "Product ID",
            placeholder="Example: P001"
        )

        category = st.selectbox(
            "Product Category",
            [
                "Electronics",
                "Clothing",
                "Food",
                "Furniture",
                "Accessories"
            ]
        )

        prediction_date = st.date_input(
            "Prediction Date",
            value=date.today()
        )

    with col2:

        quantity = st.number_input(
            "Quantity",
            min_value=1,
            value=5,
            step=1
        )

        unit_price = st.number_input(
            "Unit Price (₹)",
            min_value=0.01,
            value=1000.0,
            step=100.0
        )

        estimated_total = quantity * unit_price

        st.metric(
            "Calculated Sales Amount",
            f"₹ {estimated_total:,.2f}"
        )

    st.divider()

    if st.button(
        "🔮 Predict Sales",
        type="primary",
        use_container_width=True
    ):

        if not product_id.strip():

            st.warning("Please enter a Product ID.")

        else:

            try:

                with st.spinner("Generating prediction..."):

                    predicted_sales = predict_sales(
                        product_id=product_id.strip(),
                        category=category,
                        date=prediction_date,
                        quantity=quantity,
                        unit_price=unit_price
                    )

                st.success("Sales prediction completed!")

                st.subheader("📊 Prediction Result")

                result_col1, result_col2 = st.columns(2)

                with result_col1:

                    st.metric(
                        "Predicted Sales Amount",
                        f"₹ {predicted_sales:,.2f}"
                    )

                with result_col2:

                    st.metric(
                        "Calculated Sales Amount",
                        f"₹ {estimated_total:,.2f}"
                    )

                st.info(
                    "Prediction generated using the trained "
                    "BizMind Sales ML Model."
                )

            except Exception as error:

                st.error("Unable to generate sales prediction.")

                st.exception(error)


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
st.caption("© 2026 BizMind. All Rights Reserved.")
