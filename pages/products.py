
import streamlit as st
import pandas as pd

from backend.product_prediction import predict_product_price
from utils.helpers import get_table_data
from database.db_connection import get_connection


def get_products():
    return get_table_data("products")


def add_product(product_name, category, cost_price,
                selling_price, supplier_id, reorder_level):

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed."

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT product_id
            FROM products
            ORDER BY product_id DESC
            LIMIT 1
        """)

        result = cursor.fetchone()

        if result:
            last_id = result[0]
            try:
                next_number = int(last_id.replace("PROD", "")) + 1
            except ValueError:
                next_number = 1
        else:
            next_number = 1

        product_id = f"PROD{next_number:06d}"

        cursor.execute("""
            INSERT INTO products
            (product_id, product_name, category, cost_price,
             selling_price, supplier_id, reorder_level)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            product_id, product_name, category, cost_price,
            selling_price, supplier_id, reorder_level
        ))

        connection.commit()
        return True, f"Product added successfully. Product ID: {product_id}"

    except Exception as error:
        connection.rollback()
        return False, str(error)

    finally:
        connection.close()


def update_product(product_id, product_name, category,
                   cost_price, selling_price, supplier_id,
                   reorder_level):

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed."

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE products
            SET product_name = %s,
                category = %s,
                cost_price = %s,
                selling_price = %s,
                supplier_id = %s,
                reorder_level = %s
            WHERE product_id = %s
        """, (
            product_name, category, cost_price,
            selling_price, supplier_id, reorder_level,
            product_id
        ))

        connection.commit()
        return True, "Product updated successfully."

    except Exception as error:
        connection.rollback()
        return False, str(error)

    finally:
        connection.close()


def delete_product(product_id):

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed."

    try:
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM products
            WHERE product_id = %s
        """, (product_id,))

        connection.commit()
        return True, "Product deleted successfully."

    except Exception as error:
        connection.rollback()
        return False, str(error)

    finally:
        connection.close()


def products_page():

    st.title("Product Management")
    st.write("Add, view, edit, delete products and predict selling prices.")

    # VIEW PRODUCTS
    st.subheader("Product Records")

    product_data = get_products()

    if not product_data.empty:
        st.dataframe(product_data, use_container_width=True)
    else:
        st.info("No product records available.")

    st.divider()

    # ADD PRODUCT
    st.subheader("Add New Product")

    with st.form("add_product_form"):

        col1, col2 = st.columns(2)

        with col1:
            new_name = st.text_input("Product Name")
            new_category = st.selectbox(
                "Category",
                ["Electronics", "Accessories", "Furniture", "Other"]
            )
            new_cost = st.number_input(
                "Cost Price (₹)", min_value=0.0, step=100.0
            )
            new_selling = st.number_input(
                "Selling Price (₹)", min_value=0.0, step=100.0
            )

        with col2:
            new_supplier = st.text_input("Supplier ID (optional)")
            new_reorder = st.number_input(
                "Reorder Level", min_value=0, step=1
            )

        add_submitted = st.form_submit_button("Add Product")

        if add_submitted:

            if not new_name.strip():
                st.warning("Please enter Product Name.")

            elif new_cost <= 0 or new_selling <= 0:
                st.warning("Cost Price and Selling Price must be greater than zero.")

            else:
                success, message = add_product(
                    new_name.strip(),
                    new_category,
                    new_cost,
                    new_selling,
                    new_supplier.strip() or None,
                    new_reorder
                )

                if success:
                    st.success(message)
                    st.cache_data.clear()
                    st.rerun()
                else:
                    st.error(message)

    st.divider()

    # EDIT PRODUCT
    st.subheader("Edit Product")

    if not product_data.empty:

        product_options = product_data["product_id"].tolist()

        selected_product = st.selectbox(
            "Select Product to Edit",
            product_options
        )

        selected_row = product_data[
            product_data["product_id"] == selected_product
        ].iloc[0]

        with st.form("edit_product_form"):

            edit_name = st.text_input(
                "Product Name",
                value=str(selected_row["product_name"] or "")
            )

            edit_category = st.text_input(
                "Category",
                value=str(selected_row["category"] or "")
            )

            edit_cost = st.number_input(
                "Cost Price (₹)",
                min_value=0.0,
                value=float(selected_row["cost_price"] or 0),
                step=100.0
            )

            edit_selling = st.number_input(
                "Selling Price (₹)",
                min_value=0.0,
                value=float(selected_row["selling_price"] or 0),
                step=100.0
            )

            edit_supplier = st.text_input(
                "Supplier ID",
                value=str(selected_row["supplier_id"] or "")
            )

            edit_reorder = st.number_input(
                "Reorder Level",
                min_value=0,
                value=int(selected_row["reorder_level"] or 0),
                step=1
            )

            edit_submitted = st.form_submit_button("Update Product")

            if edit_submitted:

                if not edit_name.strip():
                    st.warning("Product Name cannot be empty.")

                else:
                    success, message = update_product(
                        selected_product,
                        edit_name.strip(),
                        edit_category,
                        edit_cost,
                        edit_selling,
                        edit_supplier.strip() or None,
                        edit_reorder
                    )

                    if success:
                        st.success(message)
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error(message)

    st.divider()

    # DELETE PRODUCT
    st.subheader("Delete Product")

    if not product_data.empty:

        delete_id = st.selectbox(
            "Select Product to Delete",
            product_data["product_id"].tolist(),
            key="delete_product_id"
        )

        confirm_delete = st.checkbox(
            "I confirm that I want to permanently delete this product.",
            key="confirm_product_delete"
        )

        if st.button("Delete Product Permanently"):

            if confirm_delete:
                success, message = delete_product(delete_id)

                if success:
                    st.success(message)
                    st.cache_data.clear()
                    st.rerun()
                else:
                    st.error(message)

            else:
                st.warning("Please confirm before deleting.")

    st.divider()

    # PRODUCT PRICE PREDICTION
    st.subheader("Product Selling Price Prediction")

    with st.form("product_prediction_form"):

        col1, col2 = st.columns(2)

        with col1:
            product_name = st.text_input(
                "Product Name",
                value="Laptop"
            )

            category = st.selectbox(
                "Prediction Category",
                ["Electronics", "Accessories", "Furniture", "Other"]
            )

            cost_price = st.number_input(
                "Prediction Cost Price (₹)",
                min_value=0.0,
                value=1000.0,
                step=100.0
            )

        with col2:
            supplier_id = st.text_input(
                "Prediction Supplier ID",
                value="SUP047"
            )

            reorder_level = st.number_input(
                "Prediction Reorder Level",
                min_value=0,
                value=20,
                step=1
            )

        submitted = st.form_submit_button("Predict Selling Price")

        if submitted:

            if not product_name.strip() or not supplier_id.strip():
                st.warning("Please enter Product Name and Supplier ID.")

            elif cost_price <= 0:
                st.warning("Cost Price must be greater than zero.")

            else:
                try:
                    prediction = predict_product_price(
                        product_name,
                        category,
                        cost_price,
                        supplier_id,
                        reorder_level
                    )

                    st.success(
                        f"Predicted Selling Price: ₹{prediction:,.2f}"
                    )

                except Exception as error:
                    st.error(f"Prediction error: {error}")
