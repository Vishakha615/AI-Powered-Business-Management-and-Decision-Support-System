
import streamlit as st
import pandas as pd

from backend.revenue_prediction import predict_revenue
from database.db_connection import get_connection
from utils.helpers import get_table_data


def get_revenue():
    return get_table_data("revenue")


def generate_revenue_id(cursor):

    cursor.execute("""
        SELECT revenue_id
        FROM revenue
        WHERE revenue_id LIKE 'REV%'
        ORDER BY revenue_id DESC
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

    return f"REV{number:06d}"


def add_revenue(revenue_date, source, description, amount, payment_mode):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = connection.cursor()

    try:
        revenue_id = generate_revenue_id(cursor)

        query = """
            INSERT INTO revenue
            (revenue_id, revenue_date, source, description, amount, payment_mode)
            VALUES (%s, %s, %s, %s, %s, %s)
        """

        values = (
            revenue_id,
            revenue_date,
            source,
            description,
            amount,
            payment_mode
        )

        cursor.execute(query, values)
        connection.commit()

        return revenue_id

    finally:
        cursor.close()
        connection.close()


def update_revenue(revenue_id, revenue_date, source,
                   description, amount, payment_mode):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = connection.cursor()

    try:
        query = """
            UPDATE revenue
            SET revenue_date = %s,
                source = %s,
                description = %s,
                amount = %s,
                payment_mode = %s
            WHERE revenue_id = %s
        """

        values = (
            revenue_date,
            source,
            description,
            amount,
            payment_mode,
            revenue_id
        )

        cursor.execute(query, values)
        connection.commit()

    finally:
        cursor.close()
        connection.close()


def delete_revenue(revenue_id):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = connection.cursor()

    try:
        cursor.execute(
            "DELETE FROM revenue WHERE revenue_id = %s",
            (revenue_id,)
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()


def revenue_page():

    st.title("Revenue Management")
    st.write("Manage revenue records and predict daily revenue.")

    # Display Revenue Records
    st.subheader("Revenue Records")

    revenue_data = get_revenue()

    if not revenue_data.empty:
        st.dataframe(
            revenue_data,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No revenue records available.")

    st.divider()

    # Add New Revenue
    st.subheader("Add New Revenue")

    with st.expander("Add Revenue Record"):

        with st.form("add_revenue_form"):

            col1, col2 = st.columns(2)

            with col1:
                revenue_date = st.date_input("Revenue Date")
                source = st.text_input("Revenue Source")

                amount = st.number_input(
                    "Revenue Amount (₹)",
                    min_value=0.01,
                    value=1.0,
                    step=100.0
                )

            with col2:
                description = st.text_input("Description")

                payment_mode = st.selectbox(
                    "Payment Mode",
                    ["Cash", "Card", "UPI", "Bank Transfer", "Other"]
                )

            submitted = st.form_submit_button("Add Revenue")

            if submitted:

                if not source.strip():
                    st.warning("Please enter the revenue source.")

                else:
                    try:
                        revenue_id = add_revenue(
                            revenue_date,
                            source.strip(),
                            description.strip(),
                            amount,
                            payment_mode
                        )

                        st.success(
                            f"Revenue record added successfully! ID: {revenue_id}"
                        )

                        st.rerun()

                    except Exception as error:
                        st.error(f"Error adding revenue: {error}")

    st.divider()

    # Edit Existing Revenue
    st.subheader("Edit Revenue")

    revenue_data = get_revenue()

    if not revenue_data.empty:

        revenue_ids = revenue_data["revenue_id"].tolist()

        selected_id = st.selectbox(
            "Select Revenue ID to Edit",
            revenue_ids,
            key="edit_revenue_id"
        )

        selected_record = revenue_data[
            revenue_data["revenue_id"] == selected_id
        ].iloc[0]

        with st.form("edit_revenue_form"):

            col1, col2 = st.columns(2)

            with col1:
                edit_date = st.date_input(
                    "Revenue Date",
                    value=pd.to_datetime(
                        selected_record["revenue_date"]
                    ).date()
                )

                edit_source = st.text_input(
                    "Revenue Source",
                    value=str(selected_record["source"] or "")
                )

                edit_amount = st.number_input(
                    "Revenue Amount (₹)",
                    min_value=0.01,
                    value=float(selected_record["amount"]),
                    step=100.0
                )

            with col2:
                edit_description = st.text_input(
                    "Description",
                    value=str(selected_record["description"] or "")
                )

                payment_options = [
                    "Cash", "Card", "UPI", "Bank Transfer", "Other"
                ]

                current_payment = selected_record["payment_mode"]

                if current_payment not in payment_options:
                    payment_options.append(current_payment)

                edit_payment = st.selectbox(
                    "Payment Mode",
                    payment_options,
                    index=payment_options.index(current_payment)
                    if current_payment else 0
                )

            update_button = st.form_submit_button("Update Revenue")

            if update_button:

                if not edit_source.strip():
                    st.warning("Please enter the revenue source.")

                else:
                    try:
                        update_revenue(
                            selected_id,
                            edit_date,
                            edit_source.strip(),
                            edit_description.strip(),
                            edit_amount,
                            edit_payment
                        )

                        st.success("Revenue updated successfully!")
                        st.rerun()

                    except Exception as error:
                        st.error(f"Error updating revenue: {error}")

    else:
        st.info("No revenue records available to edit.")

    st.divider()

    # Delete Revenue
    st.subheader("Delete Revenue")

    revenue_data = get_revenue()

    if not revenue_data.empty:

        delete_id = st.selectbox(
            "Select Revenue ID to Delete",
            revenue_data["revenue_id"].tolist(),
            key="delete_revenue_id"
        )

        confirm_delete = st.checkbox(
            "I confirm that I want to delete this revenue record."
        )

        if st.button("Delete Revenue", type="primary"):

            if confirm_delete:

                try:
                    delete_revenue(delete_id)

                    st.success("Revenue record deleted successfully!")
                    st.rerun()

                except Exception as error:
                    st.error(f"Error deleting revenue: {error}")

            else:
                st.warning("Please confirm before deleting.")

    else:
        st.info("No revenue records available to delete.")

    st.divider()

    # Revenue Prediction
    st.subheader("Daily Revenue Prediction")

    with st.form("revenue_prediction_form"):

        prediction_date = st.date_input(
            "Select Prediction Date"
        )

        submitted = st.form_submit_button("Predict Revenue")

        if submitted:

            try:
                prediction = predict_revenue(prediction_date)

                st.success(
                    f"Predicted Daily Revenue: ₹{prediction:,.2f}"
                )

            except Exception as error:
                st.error(f"Prediction error: {error}")
