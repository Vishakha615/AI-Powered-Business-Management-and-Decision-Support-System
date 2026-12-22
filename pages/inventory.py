
import streamlit as st
import pandas as pd

from backend.inventory_prediction import predict_inventory_status
from utils.helpers import get_table_data
from database.db_connection import get_connection


# =========================================
# GET INVENTORY
# =========================================

def get_inventory():
    return get_table_data("inventory")


# =========================================
# CALCULATE INVENTORY VALUES
# =========================================

def calculate_inventory(stock_quantity, reserved_quantity, reorder_level):

    available_quantity = stock_quantity - reserved_quantity

    if available_quantity <= 0:
        stock_status = "Out of Stock"
    elif available_quantity <= reorder_level:
        stock_status = "Low Stock"
    else:
        stock_status = "In Stock"

    return available_quantity, stock_status


# =========================================
# GENERATE INVENTORY ID
# =========================================

def generate_inventory_id(cursor):

    cursor.execute("""
        SELECT inventory_id
        FROM inventory
        WHERE inventory_id LIKE 'INV%'
        ORDER BY CAST(SUBSTRING(inventory_id, 4) AS UNSIGNED) DESC
        LIMIT 1
    """)

    result = cursor.fetchone()

    if result:
        last_number = int(result[0][3:])
        next_number = last_number + 1
    else:
        next_number = 1

    return f"INV{next_number:06d}"


# =========================================
# ADD INVENTORY
# =========================================

def add_inventory(product_id, stock_quantity,
                  reserved_quantity, reorder_level, warehouse):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = None

    try:
        cursor = connection.cursor()

        inventory_id = generate_inventory_id(cursor)

        available_quantity, stock_status = calculate_inventory(
            stock_quantity,
            reserved_quantity,
            reorder_level
        )

        cursor.execute("""
            INSERT INTO inventory
            (
                inventory_id,
                product_id,
                stock_quantity,
                reserved_quantity,
                available_quantity,
                reorder_level,
                stock_status,
                warehouse
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            inventory_id,
            product_id,
            stock_quantity,
            reserved_quantity,
            available_quantity,
            reorder_level,
            stock_status,
            warehouse
        ))

        connection.commit()

        return inventory_id

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor:
            cursor.close()
        connection.close()


# =========================================
# UPDATE INVENTORY
# =========================================

def update_inventory(inventory_id, product_id, stock_quantity,
                     reserved_quantity, reorder_level, warehouse):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = None

    try:
        cursor = connection.cursor()

        available_quantity, stock_status = calculate_inventory(
            stock_quantity,
            reserved_quantity,
            reorder_level
        )

        cursor.execute("""
            UPDATE inventory
            SET product_id = %s,
                stock_quantity = %s,
                reserved_quantity = %s,
                available_quantity = %s,
                reorder_level = %s,
                stock_status = %s,
                warehouse = %s
            WHERE inventory_id = %s
        """, (
            product_id,
            stock_quantity,
            reserved_quantity,
            available_quantity,
            reorder_level,
            stock_status,
            warehouse,
            inventory_id
        ))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor:
            cursor.close()
        connection.close()


# =========================================
# DELETE INVENTORY
# =========================================

def delete_inventory(inventory_id):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM inventory WHERE inventory_id = %s",
            (inventory_id,)
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor:
            cursor.close()
        connection.close()


# =========================================
# INVENTORY PAGE
# =========================================

def inventory_page():

    st.title("Inventory Management")
    st.write("Manage inventory records and predict stock status.")

    # -------------------------------------
    # VIEW INVENTORY
    # -------------------------------------

    st.subheader("Inventory Records")

    inventory_data = get_inventory()

    if not inventory_data.empty:
        st.dataframe(
            inventory_data,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No inventory records available.")

    # -------------------------------------
    # GET PRODUCTS
    # -------------------------------------

    products_data = get_table_data("products")

    if not products_data.empty:

        product_ids = products_data["product_id"].tolist()

        product_names = dict(
            zip(
                products_data["product_id"],
                products_data["product_name"]
            )
        )

    else:
        product_ids = []
        product_names = {}

    # -------------------------------------
    # ADD INVENTORY
    # -------------------------------------

    st.divider()
    st.subheader("Add New Inventory")

    if not products_data.empty:

        with st.form("add_inventory_form"):

            product_id = st.selectbox(
                "Select Product",
                product_ids,
                format_func=lambda x: f"{x} - {product_names[x]}"
            )

            stock_quantity = st.number_input(
                "Stock Quantity",
                min_value=0,
                value=50,
                step=1
            )

            reserved_quantity = st.number_input(
                "Reserved Quantity",
                min_value=0,
                value=0,
                step=1
            )

            reorder_level = st.number_input(
                "Reorder Level",
                min_value=0,
                value=20,
                step=1
            )

            warehouse = st.text_input(
                "Warehouse",
                placeholder="Enter warehouse name"
            )

            submitted = st.form_submit_button("Add Inventory")

            if submitted:

                if reserved_quantity > stock_quantity:
                    st.warning(
                        "Reserved quantity cannot exceed stock quantity."
                    )

                elif not warehouse.strip():
                    st.warning("Please enter a warehouse name.")

                else:
                    try:
                        inventory_id = add_inventory(
                            product_id,
                            stock_quantity,
                            reserved_quantity,
                            reorder_level,
                            warehouse.strip()
                        )

                        st.success(
                            f"Inventory added successfully! ID: {inventory_id}"
                        )

                        st.rerun()

                    except Exception as error:
                        st.error(f"Error adding inventory: {error}")

    else:
        st.warning("Please add products before adding inventory.")

    # -------------------------------------
    # EDIT INVENTORY
    # -------------------------------------

    st.divider()
    st.subheader("Edit Inventory")

    inventory_data = get_inventory()

    if not inventory_data.empty and product_ids:

        inventory_options = inventory_data["inventory_id"].tolist()

        selected_inventory = st.selectbox(
            "Select Inventory ID to Edit",
            inventory_options,
            key="edit_inventory_select"
        )

        inventory = inventory_data[
            inventory_data["inventory_id"] == selected_inventory
        ].iloc[0]

        with st.form("edit_inventory_form"):

            old_product_id = inventory["product_id"]

            if old_product_id in product_ids:
                default_index = product_ids.index(old_product_id)
            else:
                default_index = 0

            edit_product_id = st.selectbox(
                "Select Product",
                product_ids,
                index=default_index,
                format_func=lambda x: f"{x} - {product_names[x]}"
            )

            stock_quantity = st.number_input(
                "Stock Quantity",
                min_value=0,
                value=int(inventory["stock_quantity"]),
                step=1,
                key="edit_stock_quantity"
            )

            old_reserved = inventory["reserved_quantity"]

            if pd.isna(old_reserved):
                old_reserved = 0

            reserved_quantity = st.number_input(
                "Reserved Quantity",
                min_value=0,
                value=int(old_reserved),
                step=1,
                key="edit_reserved_quantity"
            )

            old_reorder = inventory["reorder_level"]

            if pd.isna(old_reorder):
                old_reorder = 0

            reorder_level = st.number_input(
                "Reorder Level",
                min_value=0,
                value=int(old_reorder),
                step=1,
                key="edit_reorder_level"
            )

            old_warehouse = inventory["warehouse"]

            if pd.isna(old_warehouse):
                old_warehouse = ""

            warehouse = st.text_input(
                "Warehouse",
                value=str(old_warehouse),
                key="edit_warehouse"
            )

            submitted = st.form_submit_button("Update Inventory")

            if submitted:

                if reserved_quantity > stock_quantity:
                    st.warning(
                        "Reserved quantity cannot exceed stock quantity."
                    )

                elif not warehouse.strip():
                    st.warning("Please enter a warehouse name.")

                else:
                    try:
                        update_inventory(
                            selected_inventory,
                            edit_product_id,
                            stock_quantity,
                            reserved_quantity,
                            reorder_level,
                            warehouse.strip()
                        )

                        st.success("Inventory updated successfully!")
                        st.rerun()

                    except Exception as error:
                        st.error(f"Error updating inventory: {error}")

    elif inventory_data.empty:
        st.info("No inventory records available to edit.")

    else:
        st.warning("Products are required to edit inventory.")

    # -------------------------------------
    # DELETE INVENTORY
    # -------------------------------------

    st.divider()
    st.subheader("Delete Inventory")

    inventory_data = get_inventory()

    if not inventory_data.empty:

        delete_inventory_id = st.selectbox(
            "Select Inventory ID to Delete",
            inventory_data["inventory_id"].tolist(),
            key="delete_inventory_select"
        )

        confirm_delete = st.checkbox(
            "I confirm that I want to delete this inventory record."
        )

        if st.button("Delete Inventory"):

            if confirm_delete:

                try:
                    delete_inventory(delete_inventory_id)

                    st.success("Inventory deleted successfully!")
                    st.rerun()

                except Exception as error:
                    st.error(f"Error deleting inventory: {error}")

            else:
                st.warning("Please confirm before deleting.")

    else:
        st.info("No inventory records available to delete.")

    # -------------------------------------
    # INVENTORY STATUS PREDICTION
    # -------------------------------------

    st.divider()
    st.subheader("Inventory Status Prediction")

    with st.form("inventory_prediction_form"):

        col1, col2 = st.columns(2)

        with col1:

            product_id = st.selectbox(
                "Product ID",
                [f"P{i:03d}" for i in range(1, 21)],
                key="prediction_product_id"
            )

            stock_quantity = st.number_input(
                "Stock Quantity",
                min_value=0,
                value=50,
                step=1,
                key="prediction_stock"
            )

            reserved_quantity = st.number_input(
                "Reserved Quantity",
                min_value=0,
                value=5,
                step=1,
                key="prediction_reserved"
            )

        with col2:

            reorder_level = st.number_input(
                "Reorder Level",
                min_value=0,
                value=20,
                step=1,
                key="prediction_reorder"
            )

            warehouse = st.selectbox(
                "Warehouse",
                ["Warehouse A", "Warehouse B", "Warehouse C"],
                key="prediction_warehouse"
            )

        submitted = st.form_submit_button(
            "Predict Inventory Status"
        )

        if submitted:

            if reserved_quantity > stock_quantity:

                st.warning(
                    "Reserved quantity cannot exceed stock quantity."
                )

            else:

                try:
                    prediction = predict_inventory_status(
                        stock_quantity,
                        reserved_quantity,
                        reorder_level,
                        product_id,
                        warehouse
                    )

                    if prediction == "In Stock":
                        st.success(
                            f"Inventory Status: {prediction}"
                        )

                    elif prediction == "Low Stock":
                        st.warning(
                            f"Inventory Status: {prediction}"
                        )

                    else:
                        st.error(
                            f"Inventory Status: {prediction}"
                        )

                except Exception as error:
                    st.error(
                        f"Prediction error: {error}"
                    )
