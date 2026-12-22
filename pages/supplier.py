
import streamlit as st
from utils.helpers import get_table_data


# Page Configuration
st.set_page_config(
    page_title="Supplier Dashboard | VentureMind",
    page_icon="🏭",
    layout="wide"
)


# Check Supplier Login
if not st.session_state.get("logged_in"):
    st.warning("Please log in first.")
    st.switch_page("pages/login.py")
    st.stop()

if st.session_state.get("role", "").lower() != "supplier":
    st.error("You do not have permission to access this page.")
    st.stop()


# Load Database Records
username = st.session_state.get("username", "Supplier")

suppliers = get_table_data("suppliers")
products = get_table_data("products")
inventory = get_table_data("inventory")


# Dashboard Styling
st.markdown("""
<style>

    .main {
        background-color: #f4f8fc;
    }

    .block-container {
        padding-top: 1.5rem;
    }

    h1, h2, h3 {
        color: #123b66;
        font-weight: 700;
    }

    div[data-testid="stMetric"] {
        background-color: white;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #d9e5f2;
        box-shadow: 0 2px 6px rgba(0,0,0,0.04);
    }

    div[data-testid="stMetricLabel"] {
        color: #42617f;
        font-weight: 600;
    }

    div[data-testid="stMetricValue"] {
        color: #123b66;
        font-weight: 700;
    }

</style>
""", unsafe_allow_html=True)


# Dashboard Header
col1, col2 = st.columns([4, 1])

with col1:
    st.title("🏭 VentureMind")
    st.subheader("Supplier Dashboard")
    st.write(f"Welcome back, **{username}!**")
    st.caption("Supplier Workspace | Business Management System")

with col2:
    st.write("")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.clear()
        st.switch_page("pages/login.py")

st.divider()


# Dashboard Overview
st.header("📊 Dashboard Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total Suppliers", len(suppliers))

with col2:
    st.metric("Total Products", len(products))

with col3:
    st.metric("Inventory Records", len(inventory))

st.divider()


# Supplier Information
st.header("🏭 Supplier Information")

if not suppliers.empty:
    st.dataframe(
        suppliers,
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No supplier records are currently available.")

st.divider()


# Product Information
st.header("📦 Product Information")

if not products.empty:
    st.dataframe(
        products,
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No product records are currently available.")

st.divider()


# Inventory Information
st.header("📋 Inventory Information")

if not inventory.empty:
    st.dataframe(
        inventory,
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No inventory records are currently available.")

st.divider()


# Refresh Dashboard
if st.button("🔄 Refresh Dashboard", use_container_width=True):
    st.rerun()


# Footer
st.divider()
st.caption("© 2026 VentureMind. All Rights Reserved.")
