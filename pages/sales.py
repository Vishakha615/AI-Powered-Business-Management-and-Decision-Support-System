
import streamlit as st
import pandas as pd

from backend.sales_prediction import predict_sales
from utils.helpers import get_table_data
from database.db_connection import get_connection


# =========================================
# GET SALES
# =========================================

def get_sales():
    return get_table_data("sales")


# =========================================
# GENERATE SALE ID
# =========================================

def generate_sale_id(cursor):

    cursor.execute("""
        SELECT sale_id
        FROM sales
        WHERE sale_id LIKE 'SALE%'
        ORDER BY CAST(SUBSTRING(sale_id, 5) AS UNSIGNED) DESC
        LIMIT 1
    """)

    result = cursor.fetchone()

    if result:
        last_number = int(result[0][4:])
        next_number = last_number + 1
    else:
        next_number = 1

    return f"SALE{next_number:06d}"


# =========================================
# ADD SALE
# =========================================

def add_sale(sale_date, product_id, product_name,
             category, quantity, unit_price):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = None

    try:
        cursor = connection.cursor()

        sale_id = generate_sale_id(cursor)
        total_amount = quantity * unit_price

        cursor.execute("""
            INSERT INTO sales
            (sale_id, sale_date, product_id, product_name,
             category, quantity, unit_price, total_amount)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            sale_id, sale_date, product_id, product_name,
            category, quantity, unit_price, total_amount
        ))

        connection.commit()

        return sale_id

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor:
            cursor.close()
        connection.close()


# =========================================
# UPDATE SALE
# =========================================

def update_sale(sale_id, sale_date, product_id,
                product_name, category, quantity, unit_price):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = None

    try:
        cursor = connection.cursor()

        total_amount = quantity * unit_price

        cursor.execute("""
            UPDATE sales
            SET sale_date = %s,
                product_id = %s,
                product_name = %s,
                category = %s,
                quantity = %s,
                unit_price = %s,
                total_amount = %s
            WHERE sale_id = %s
        """, (
            sale_date, product_id, product_name,
            category, quantity, unit_price,
            total_amount, sale_id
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
# DELETE SALE
# =========================================

def delete_sale(sale_id):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM sales WHERE sale_id = %s",
            (sale_id,)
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
# SALES PAGE
# =========================================

def sales_page():

    st.title("Sales Management")
    st.write("Manage sales records and predict sales.")

    # -------------------------------------
    # VIEW SALES
    # -------------------------------------

    st.subheader("Sales Records")

    sales_data = get_sales()

    if not sales_data.empty:
        st.dataframe(
            sales_data,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No sales records available.")

    # -------------------------------------
    # GET PRODUCTS
    # -------------------------------------

    products_data = get_table_data("products")

    if not products_data.empty:

        product_ids = products_data["product_id"].tolist()

        product_labels = dict(
            zip(
                products_data["product_id"],
                products_data["product_name"]
            )
        )

    else:
        product_ids = []
        product_labels = {}

    # -------------------------------------
    # ADD NEW SALE
    # -------------------------------------

    st.divider()
    st.subheader("Add New Sale")

    if not products_data.empty:

        with st.form("add_sale_form"):

            selected_product = st.selectbox(
                "Select Product",
                product_ids,
                format_func=lambda x: f"{x} - {product_labels[x]}"
            )

            product = products_data[
                products_data["product_id"] == selected_product
            ].iloc[0]

            sale_date = st.date_input("Sale Date")

            quantity = st.number_input(
                "Quantity",
                min_value=1,
                step=1
            )

            price = product["selling_price"]

            if pd.isna(price):
                price = 0.0

            unit_price = st.number_input(
                "Unit Price (₹)",
                min_value=0.0,
                value=float(price),
                step=1.0
            )

            total_amount = quantity * unit_price

            st.write(f"Total Amount: ₹{total_amount:,.2f}")

            submitted = st.form_submit_button("Add Sale")

            if submitted:

                try:
                    category = product["category"]

                    if pd.isna(category):
                        category = None

                    sale_id = add_sale(
                        sale_date,
                        selected_product,
                        product["product_name"],
                        category,
                        quantity,
                        unit_price
                    )

                    st.success(
                        f"Sale added successfully! Sale ID: {sale_id}"
                    )

                    st.rerun()

                except Exception as error:
                    st.error(f"Error adding sale: {error}")

    else:
        st.warning("Please add products before recording sales.")

    # -------------------------------------
    # EDIT SALE
    # -------------------------------------

    st.divider()
    st.subheader("Edit Sale")

    sales_data = get_sales()

    if not sales_data.empty and product_ids:

        selected_sale = st.selectbox(
            "Select Sale ID to Edit",
            sales_data["sale_id"].tolist(),
            key="edit_sale_select"
        )

        sale = sales_data[
            sales_data["sale_id"] == selected_sale
        ].iloc[0]

        with st.form("edit_sale_form"):

            sale_date = st.date_input(
                "Sale Date",
                value=pd.to_datetime(sale["sale_date"]).date(),
                key="edit_sale_date"
            )

            old_product_id = sale["product_id"]

            if old_product_id in product_ids:
                default_index = product_ids.index(old_product_id)
            else:
                default_index = 0

            edit_product_id = st.selectbox(
                "Select Product",
                product_ids,
                index=default_index,
                format_func=lambda x: f"{x} - {product_labels[x]}"
            )

            edit_product = products_data[
                products_data["product_id"] == edit_product_id
            ].iloc[0]

            quantity = st.number_input(
                "Quantity",
                min_value=1,
                value=int(sale["quantity"]),
                step=1,
                key="edit_quantity"
            )

            old_price = sale["unit_price"]

            if pd.isna(old_price):
                old_price = 0.0

            unit_price = st.number_input(
                "Unit Price (₹)",
                min_value=0.0,
                value=float(old_price),
                step=1.0,
                key="edit_unit_price"
            )

            st.write(
                f"Updated Total: ₹{quantity * unit_price:,.2f}"
            )

            submitted = st.form_submit_button("Update Sale")

            if submitted:

                try:
                    category = edit_product["category"]

                    if pd.isna(category):
                        category = None

                    update_sale(
                        selected_sale,
                        sale_date,
                        edit_product_id,
                        edit_product["product_name"],
                        category,
                        quantity,
                        unit_price
                    )

                    st.success("Sale updated successfully!")
                    st.rerun()

                except Exception as error:
                    st.error(f"Error updating sale: {error}")

    elif sales_data.empty:
        st.info("No sales available to edit.")

    else:
        st.warning("Products are required to edit a sale.")

    # -------------------------------------
    # DELETE SALE
    # -------------------------------------

    st.divider()
    st.subheader("Delete Sale")

    sales_data = get_sales()

    if not sales_data.empty:

        delete_sale_id = st.selectbox(
            "Select Sale ID to Delete",
            sales_data["sale_id"].tolist(),
            key="delete_sale_select"
        )

        confirm_delete = st.checkbox(
            "I confirm that I want to delete this sale."
        )

        if st.button("Delete Sale"):

            if confirm_delete:

                try:
                    delete_sale(delete_sale_id)

                    st.success("Sale deleted successfully!")
                    st.rerun()

                except Exception as error:
                    st.error(f"Error deleting sale: {error}")

            else:
                st.warning("Please confirm before deleting.")

    else:
        st.info("No sales available to delete.")

    # -------------------------------------
    # SALES PREDICTION
    # -------------------------------------

    st.divider()
    st.subheader("Sales Prediction")

    with st.form("sales_prediction_form"):

        product_id = st.text_input("Product ID")

        category = st.text_input("Product Category")

        date = st.date_input(
            "Prediction Date",
            key="prediction_date"
        )

        quantity = st.number_input(
            "Quantity",
            min_value=1,
            step=1,
            key="prediction_quantity"
        )

        unit_price = st.number_input(
            "Unit Price",
            min_value=0.0,
            step=1.0,
            key="prediction_price"
        )

        submitted = st.form_submit_button("Predict Sales")

        if submitted:

            try:
                prediction = predict_sales(
                    product_id,
                    category,
                    date,
                    quantity,
                    unit_price
                )

                st.success(
                    f"Predicted Sales Amount: ₹{prediction:,.2f}"
                )

            except Exception as error:
                st.error(f"Prediction error: {error}")
