
import streamlit as st
import pandas as pd

from backend.demand_prediction import predict_demand
from database.db_connection import get_connection
from utils.helpers import get_table_data


def get_demand():
    return get_table_data("demand")


def get_products():
    return get_table_data("products")


def generate_demand_id(cursor):

    cursor.execute("""
        SELECT demand_id
        FROM demand
        WHERE demand_id LIKE 'DEM%'
        ORDER BY demand_id DESC
        LIMIT 1
    """)

    result = cursor.fetchone()

    if result:
        last_id = result[0]

        try:
            number = int(last_id[3:]) + 1
        except (ValueError, TypeError):
            number = 1
    else:
        number = 1

    return f"DEM{number:06d}"


def add_demand(demand_date, product_id, units_sold, demand_quantity):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = connection.cursor()

    try:
        demand_id = generate_demand_id(cursor)

        query = """
            INSERT INTO demand
            (demand_id, demand_date, product_id, units_sold, demand_quantity)
            VALUES (%s, %s, %s, %s, %s)
        """

        values = (
            demand_id,
            demand_date,
            product_id,
            units_sold,
            demand_quantity
        )

        cursor.execute(query, values)
        connection.commit()

        return demand_id

    finally:
        cursor.close()
        connection.close()


def update_demand(demand_id, demand_date, product_id,
                  units_sold, demand_quantity):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = connection.cursor()

    try:
        query = """
            UPDATE demand
            SET demand_date = %s,
                product_id = %s,
                units_sold = %s,
                demand_quantity = %s
            WHERE demand_id = %s
        """

        values = (
            demand_date,
            product_id,
            units_sold,
            demand_quantity,
            demand_id
        )

        cursor.execute(query, values)
        connection.commit()

    finally:
        cursor.close()
        connection.close()


def delete_demand(demand_id):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = connection.cursor()

    try:
        cursor.execute(
            "DELETE FROM demand WHERE demand_id = %s",
            (demand_id,)
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()


def demand_page():

    st.title("Demand Management")
    st.write("Manage product demand records and predict future demand.")

    products = get_products()

    if products.empty:
        st.warning(
            "No products found. Please add products before managing demand."
        )
        return

    product_ids = products["product_id"].dropna().tolist()

    product_names = {}

    for _, row in products.iterrows():
        product_names[row["product_id"]] = row["product_name"]

    product_options = [
        f"{pid} - {product_names.get(pid, '')}"
        for pid in product_ids
    ]

    # Display Demand Records
    st.subheader("Demand Records")

    demand_data = get_demand()

    if not demand_data.empty:
        st.dataframe(
            demand_data,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No demand records available.")

    st.divider()

    # Add New Demand
    st.subheader("Add New Demand")

    with st.expander("Add Demand Record"):

        with st.form("add_demand_form"):

            col1, col2 = st.columns(2)

            with col1:
                demand_date = st.date_input("Demand Date")

                selected_product = st.selectbox(
                    "Product",
                    product_ids,
                    format_func=lambda x: f"{x} - {product_names.get(x, '')}"
                )

            with col2:
                units_sold = st.number_input(
                    "Units Sold",
                    min_value=0,
                    value=0,
                    step=1
                )

                demand_quantity = st.number_input(
                    "Demand Quantity",
                    min_value=0,
                    value=0,
                    step=1
                )

            submitted = st.form_submit_button("Add Demand")

            if submitted:

                if demand_quantity < units_sold:
                    st.warning(
                        "Demand Quantity should not be less than Units Sold."
                    )

                else:
                    try:
                        demand_id = add_demand(
                            demand_date,
                            selected_product,
                            units_sold,
                            demand_quantity
                        )

                        st.success(
                            f"Demand record added successfully! ID: {demand_id}"
                        )

                        st.rerun()

                    except Exception as error:
                        st.error(f"Error adding demand: {error}")

    st.divider()

    # Edit Existing Demand
    st.subheader("Edit Demand")

    demand_data = get_demand()

    if not demand_data.empty:

        demand_ids = demand_data["demand_id"].tolist()

        selected_id = st.selectbox(
            "Select Demand ID to Edit",
            demand_ids,
            key="edit_demand_id"
        )

        selected_record = demand_data[
            demand_data["demand_id"] == selected_id
        ].iloc[0]

        current_product = selected_record["product_id"]

        if current_product not in product_ids:
            st.warning(
                "The product linked to this record is no longer available."
            )
        else:

            with st.form("edit_demand_form"):

                col1, col2 = st.columns(2)

                with col1:
                    edit_date = st.date_input(
                        "Demand Date",
                        value=pd.to_datetime(
                            selected_record["demand_date"]
                        ).date()
                    )

                    edit_product = st.selectbox(
                        "Product",
                        product_ids,
                        index=product_ids.index(current_product),
                        format_func=lambda x: f"{x} - {product_names.get(x, '')}"
                    )

                with col2:
                    edit_units = st.number_input(
                        "Units Sold",
                        min_value=0,
                        value=int(selected_record["units_sold"] or 0),
                        step=1
                    )

                    edit_quantity = st.number_input(
                        "Demand Quantity",
                        min_value=0,
                        value=int(selected_record["demand_quantity"] or 0),
                        step=1
                    )

                update_button = st.form_submit_button("Update Demand")

                if update_button:

                    if edit_quantity < edit_units:
                        st.warning(
                            "Demand Quantity should not be less than Units Sold."
                        )

                    else:
                        try:
                            update_demand(
                                selected_id,
                                edit_date,
                                edit_product,
                                edit_units,
                                edit_quantity
                            )

                            st.success("Demand updated successfully!")
                            st.rerun()

                        except Exception as error:
                            st.error(f"Error updating demand: {error}")

    else:
        st.info("No demand records available to edit.")

    st.divider()

    # Delete Demand
    st.subheader("Delete Demand")

    demand_data = get_demand()

    if not demand_data.empty:

        delete_id = st.selectbox(
            "Select Demand ID to Delete",
            demand_data["demand_id"].tolist(),
            key="delete_demand_id"
        )

        confirm_delete = st.checkbox(
            "I confirm that I want to delete this demand record."
        )

        if st.button("Delete Demand", type="primary"):

            if confirm_delete:

                try:
                    delete_demand(delete_id)

                    st.success("Demand deleted successfully!")
                    st.rerun()

                except Exception as error:
                    st.error(f"Error deleting demand: {error}")

            else:
                st.warning("Please confirm before deleting.")

    else:
        st.info("No demand records available to delete.")

    st.divider()

    # Demand Prediction
    st.subheader("Demand Prediction")

    with st.form("demand_prediction_form"):

        prediction_product = st.selectbox(
            "Product ID",
            product_ids,
            format_func=lambda x: f"{x} - {product_names.get(x, '')}",
            key="prediction_product"
        )

        prediction_date = st.date_input(
            "Prediction Date",
            key="prediction_demand_date"
        )

        submitted = st.form_submit_button("Predict Demand")

        if submitted:

            try:
                prediction = predict_demand(
                    prediction_product,
                    prediction_date
                )

                st.success(
                    f"Predicted Demand Quantity: {prediction:.0f} units"
                )

            except Exception as error:
                st.error(f"Prediction error: {error}")
