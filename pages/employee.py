
import streamlit as st
import pandas as pd

from utils.helpers import get_table_data


# --------------------------------
# Employee Login and Access Check
# --------------------------------

if not st.session_state.get("logged_in"):
    st.warning("Please log in first.")
    st.switch_page("pages/login.py")
    st.stop()

if st.session_state.get("role", "").lower() != "employee":
    st.error("You do not have permission to access this page.")
    st.stop()


# --------------------------------
# Load Database Records
# --------------------------------

products = get_table_data("products")
inventory = get_table_data("inventory")
sales = get_table_data("sales")

username = st.session_state.get("username", "Employee")


# --------------------------------
# Dashboard Design
# --------------------------------

st.set_page_config(
    page_title="Employee Dashboard | VentureMind",
    page_icon="👨‍💼",
    layout="wide"
)

# Custom styling
st.markdown("""
<style>

.main {
    background-color: #F5F8FC;
}

.block-container {
    padding-top: 2rem;
}

.metric-card {
    background-color: white;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #E2E8F0;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}

.dashboard-heading {
    color: #173B70;
    font-weight: 700;
}

</style>
""", unsafe_allow_html=True)


# --------------------------------
# Header
# --------------------------------

col1, col2 = st.columns([4, 1])

with col1:
    st.title("🚀 VentureMind")
    st.subheader("Employee Dashboard")
    st.write(f"Welcome back, **{username}**!")

with col2:
    st.write("")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.clear()
        st.switch_page("pages/login.py")


st.divider()


# --------------------------------
# Dashboard Overview
# --------------------------------

st.header("📊 Dashboard Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        label="📦 Total Products",
        value=len(products)
    )

with col2:
    st.metric(
        label="🏬 Inventory Records",
        value=len(inventory)
    )

with col3:
    st.metric(
        label="🛒 Total Sales Records",
        value=len(sales)
    )


st.divider()


# --------------------------------
# Available Products
# --------------------------------

st.header("📦 Available Products")

if not products.empty:

    st.dataframe(
        products,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No product records are currently available.")


st.divider()


# --------------------------------
# Inventory Information
# --------------------------------

st.header("📋 Inventory Information")

if not inventory.empty:

    st.dataframe(
        inventory,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No inventory records are currently available.")


# --------------------------------
# Low Stock Alerts
# --------------------------------

st.divider()

st.header("⚠️ Low Stock Alerts")

if not inventory.empty:

    if "stock_status" in inventory.columns:

        low_stock = inventory[
            inventory["stock_status"].astype(str).str.lower().isin(
                ["low stock", "out of stock"]
            )
        ]

        if not low_stock.empty:

            st.warning(
                f"{len(low_stock)} inventory record(s) need attention."
            )

            st.dataframe(
                low_stock,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.success("All inventory records are currently in good condition.")

    else:
        st.info("Stock status information is not available.")

else:
    st.info("No inventory records are available for stock monitoring.")


st.divider()


# --------------------------------
# Refresh Dashboard
# --------------------------------

col1, col2 = st.columns([1, 5])

with col1:
    if st.button("🔄 Refresh Dashboard", use_container_width=True):
        st.rerun()


# --------------------------------
# Footer
# --------------------------------

st.caption("© 2026 VentureMind. All Rights Reserved.")
