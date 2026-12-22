
import streamlit as st
import pandas as pd

from backend.expense_prediction import predict_expense
from database.db_connection import get_connection
from utils.helpers import get_table_data


def get_expenses():
    return get_table_data("expenses")


def generate_expense_id(cursor):

    cursor.execute("""
        SELECT expense_id
        FROM expenses
        WHERE expense_id LIKE 'EXP%'
        ORDER BY expense_id DESC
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

    return f"EXP{number:06d}"


def add_expense(expense_date, category, description,
                amount, department, payment_mode):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = connection.cursor()

    try:
        expense_id = generate_expense_id(cursor)

        query = """
            INSERT INTO expenses
            (expense_id, expense_date, category, description,
             amount, department, payment_mode)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            expense_id,
            expense_date,
            category,
            description,
            amount,
            department,
            payment_mode
        )

        cursor.execute(query, values)
        connection.commit()

        return expense_id

    finally:
        cursor.close()
        connection.close()


def update_expense(expense_id, expense_date, category,
                   description, amount, department, payment_mode):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = connection.cursor()

    try:
        query = """
            UPDATE expenses
            SET expense_date = %s,
                category = %s,
                description = %s,
                amount = %s,
                department = %s,
                payment_mode = %s
            WHERE expense_id = %s
        """

        values = (
            expense_date,
            category,
            description,
            amount,
            department,
            payment_mode,
            expense_id
        )

        cursor.execute(query, values)
        connection.commit()

    finally:
        cursor.close()
        connection.close()


def delete_expense(expense_id):

    connection = get_connection()

    if connection is None:
        raise Exception("Database connection failed.")

    cursor = connection.cursor()

    try:
        cursor.execute(
            "DELETE FROM expenses WHERE expense_id = %s",
            (expense_id,)
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()


def expenses_page():

    st.title("Expense Management")
    st.write("Manage business expenses and predict future expenses.")

    # Display Expense Records
    st.subheader("Expense Records")

    expense_data = get_expenses()

    if not expense_data.empty:
        st.dataframe(
            expense_data,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No expense records available.")

    st.divider()

    # Add New Expense
    st.subheader("Add New Expense")

    with st.expander("Add Expense Record"):

        with st.form("add_expense_form"):

            col1, col2 = st.columns(2)

            with col1:
                expense_date = st.date_input("Expense Date")

                category = st.selectbox(
                    "Expense Category",
                    ["Maintenance", "Utilities", "Miscellaneous"]
                )

                amount = st.number_input(
                    "Expense Amount (₹)",
                    min_value=0.01,
                    value=1.0,
                    step=100.0
                )

            with col2:
                description = st.text_input("Expense Description")

                department = st.selectbox(
                    "Department",
                    [
                        "Administration",
                        "Marketing",
                        "Operations",
                        "Warehouse",
                        "IT"
                    ]
                )

                payment_mode = st.selectbox(
                    "Payment Mode",
                    ["UPI", "Cash", "Bank Transfer", "Card"]
                )

            submitted = st.form_submit_button("Add Expense")

            if submitted:

                if not description.strip():
                    st.warning("Please enter an expense description.")

                else:
                    try:
                        expense_id = add_expense(
                            expense_date,
                            category,
                            description.strip(),
                            amount,
                            department,
                            payment_mode
                        )

                        st.success(
                            f"Expense added successfully! ID: {expense_id}"
                        )

                        st.rerun()

                    except Exception as error:
                        st.error(f"Error adding expense: {error}")

    st.divider()

    # Edit Existing Expense
    st.subheader("Edit Expense")

    expense_data = get_expenses()

    if not expense_data.empty:

        expense_ids = expense_data["expense_id"].tolist()

        selected_id = st.selectbox(
            "Select Expense ID to Edit",
            expense_ids,
            key="edit_expense_id"
        )

        selected_record = expense_data[
            expense_data["expense_id"] == selected_id
        ].iloc[0]

        with st.form("edit_expense_form"):

            col1, col2 = st.columns(2)

            with col1:
                edit_date = st.date_input(
                    "Expense Date",
                    value=pd.to_datetime(
                        selected_record["expense_date"]
                    ).date()
                )

                category_options = [
                    "Maintenance", "Utilities", "Miscellaneous"
                ]

                current_category = selected_record["category"]

                if pd.notna(current_category) and current_category not in category_options:
                    category_options.append(current_category)

                edit_category = st.selectbox(
                    "Expense Category",
                    category_options,
                    index=category_options.index(current_category)
                    if pd.notna(current_category) else 0
                )

                edit_amount = st.number_input(
                    "Expense Amount (₹)",
                    min_value=0.01,
                    value=float(selected_record["amount"]),
                    step=100.0
                )

            with col2:
                edit_description = st.text_input(
                    "Expense Description",
                    value=str(selected_record["description"] or "")
                )

                department_options = [
                    "Administration",
                    "Marketing",
                    "Operations",
                    "Warehouse",
                    "IT"
                ]

                current_department = selected_record["department"]

                if pd.notna(current_department) and current_department not in department_options:
                    department_options.append(current_department)

                edit_department = st.selectbox(
                    "Department",
                    department_options,
                    index=department_options.index(current_department)
                    if pd.notna(current_department) else 0
                )

                payment_options = [
                    "UPI", "Cash", "Bank Transfer", "Card"
                ]

                current_payment = selected_record["payment_mode"]

                if pd.notna(current_payment) and current_payment not in payment_options:
                    payment_options.append(current_payment)

                edit_payment = st.selectbox(
                    "Payment Mode",
                    payment_options,
                    index=payment_options.index(current_payment)
                    if pd.notna(current_payment) else 0
                )

            update_button = st.form_submit_button("Update Expense")

            if update_button:

                if not edit_description.strip():
                    st.warning("Please enter an expense description.")

                else:
                    try:
                        update_expense(
                            selected_id,
                            edit_date,
                            edit_category,
                            edit_description.strip(),
                            edit_amount,
                            edit_department,
                            edit_payment
                        )

                        st.success("Expense updated successfully!")
                        st.rerun()

                    except Exception as error:
                        st.error(f"Error updating expense: {error}")

    else:
        st.info("No expense records available to edit.")

    st.divider()

    # Delete Expense
    st.subheader("Delete Expense")

    expense_data = get_expenses()

    if not expense_data.empty:

        delete_id = st.selectbox(
            "Select Expense ID to Delete",
            expense_data["expense_id"].tolist(),
            key="delete_expense_id"
        )

        confirm_delete = st.checkbox(
            "I confirm that I want to delete this expense record."
        )

        if st.button("Delete Expense", type="primary"):

            if confirm_delete:

                try:
                    delete_expense(delete_id)

                    st.success("Expense deleted successfully!")
                    st.rerun()

                except Exception as error:
                    st.error(f"Error deleting expense: {error}")

            else:
                st.warning("Please confirm before deleting.")

    else:
        st.info("No expense records available to delete.")

    st.divider()

    # Expense Prediction
    st.subheader("Expense Prediction")

    with st.form("expense_prediction_form"):

        category = st.selectbox(
            "Expense Category",
            ["Maintenance", "Utilities", "Miscellaneous"],
            key="prediction_category"
        )

        description = st.text_input(
            "Expense Description",
            key="prediction_description"
        )

        department = st.selectbox(
            "Department",
            [
                "Administration",
                "Marketing",
                "Operations",
                "Warehouse",
                "IT"
            ],
            key="prediction_department"
        )

        payment_mode = st.selectbox(
            "Payment Mode",
            ["UPI", "Cash", "Bank Transfer", "Card"],
            key="prediction_payment_mode"
        )

        date = st.date_input(
            "Prediction Date",
            key="prediction_date"
        )

        submitted = st.form_submit_button("Predict Expense")

        if submitted:

            if not description.strip():
                st.warning("Please enter an expense description.")

            else:
                try:
                    prediction = predict_expense(
                        category,
                        description,
                        department,
                        payment_mode,
                        date
                    )

                    st.success(
                        f"Predicted Expense Amount: ₹{prediction:,.2f}"
                    )

                except Exception as error:
                    st.error(f"Prediction error: {error}")
