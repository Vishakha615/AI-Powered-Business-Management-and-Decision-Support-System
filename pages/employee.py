
import streamlit as st
from utils.helpers import get_table_data


# Check employee login
if not st.session_state.get("logged_in"):
    st.warning("Please log in first.")
    st.switch_page("pages/login.py")

if st.session_state.get("role", "").lower() != "employee":
    st.error("You do not have permission to access this page.")
    st.stop()


# Dashboard heading
username = st.session_state.get("username", "Employee")

st.title("👨‍💼 Employee Dashboard")
st.subheader(f"Welcome, {username}!")
st.write("Welcome to your VentureMind workspace.")
st.divider()


# Load existing database records
products = get_table_data("products")
inventory = get_table_data("inventory")
sales = get_table_data("sales")


# Dashboard overview
st.header("📊 Dashboard Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total Products", len(products))

with col2:
    st.metric("Inventory Records", len(inventory))

with col3:
    st.metric("Total Sales Records", len(sales))


st.divider()


# Products section
st.header("📦 Available Products")

if not products.empty:
    st.dataframe(products, use_container_width=True, hide_index=True)
else:
    st.info("No product records are currently available.")


st.divider()


# Inventory section
st.header("📋 Inventory Information")

if not inventory.empty:
    st.dataframe(inventory, use_container_width=True, hide_index=True)
else:
    st.info("No inventory records are currently available.")


st.divider()


# Refresh dashboard
if st.button("🔄 Refresh Dashboard"):
    st.rerun()


# Logout
if st.button("🚪 Logout"):
    st.session_state.clear()
    st.switch_page("pages/login.py")


st.caption("© 2026 VentureMind. All Rights Reserved.")
