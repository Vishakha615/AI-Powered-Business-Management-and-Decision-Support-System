
import streamlit as st
import pandas as pd
from database.db_connection import get_connection


def get_all_suppliers():

    connection = get_connection()

    if connection is None:
        return pd.DataFrame()

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                s.supplier_id,
                s.supplier_name,
                s.contact_person,
                s.phone,
                s.email,
                s.address,
                s.user_id,
                u.username,
                u.account_status
            FROM suppliers s
            LEFT JOIN users u
                ON s.user_id = u.user_id
            ORDER BY s.supplier_name
        """)

        suppliers = cursor.fetchall()

        return pd.DataFrame(suppliers)

    except Exception as error:
        st.error(f"Error fetching suppliers: {error}")
        return pd.DataFrame()

    finally:
        connection.close()


def update_supplier_details(
    supplier_id,
    user_id,
    supplier_name,
    contact_person,
    phone,
    email,
    address
):

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE suppliers
            SET supplier_name = %s,
                contact_person = %s,
                phone = %s,
                email = %s,
                address = %s
            WHERE supplier_id = %s
        """, (
            supplier_name,
            contact_person or None,
            phone or None,
            email or None,
            address or None,
            supplier_id
        ))

        if user_id is not None:
            cursor.execute("""
                UPDATE users
                SET email = %s
                WHERE user_id = %s
                  AND LOWER(role) = 'supplier'
            """, (email or None, user_id))

        connection.commit()
        return True

    except Exception as error:
        connection.rollback()
        st.error(f"Error updating supplier: {error}")
        return False

    finally:
        connection.close()


def update_supplier_status(user_id, new_status):

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE users
            SET account_status = %s
            WHERE user_id = %s
              AND LOWER(role) = 'supplier'
              AND account_status IN ('Approved', 'Inactive')
        """, (new_status, user_id))

        if cursor.rowcount == 0:
            connection.rollback()
            return False

        connection.commit()
        return True

    except Exception as error:
        connection.rollback()
        st.error(f"Error updating supplier account status: {error}")
        return False

    finally:
        connection.close()


# Admin-only permanent supplier deletion
def delete_supplier(supplier_id, user_id):

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        # Delete supplier profile first
        cursor.execute("""
            DELETE FROM suppliers
            WHERE supplier_id = %s
        """, (supplier_id,))

        if cursor.rowcount == 0:
            connection.rollback()
            return False

        # Delete linked login account, if available
        if user_id is not None:

            cursor.execute("""
                DELETE FROM users
                WHERE user_id = %s
                  AND LOWER(role) = 'supplier'
            """, (user_id,))

            if cursor.rowcount == 0:
                connection.rollback()
                return False

        connection.commit()
        return True

    except Exception as error:
        connection.rollback()
        st.error(f"Error deleting supplier: {error}")
        return False

    finally:
        connection.close()


def manage_suppliers_page():

    is_admin = (
        st.session_state.get("role", "").lower() == "admin"
    )

    st.title("🏭 Supplier Management")
    st.write("View, search, update and manage supplier accounts.")

    suppliers_df = get_all_suppliers()

    if suppliers_df.empty:
        st.info("No supplier records found.")
        return

    total_suppliers = len(suppliers_df)

    active_suppliers = (
        suppliers_df["account_status"].astype(str).str.lower() == "approved"
    ).sum()

    inactive_suppliers = (
        suppliers_df["account_status"].astype(str).str.lower() == "inactive"
    ).sum()

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Suppliers", total_suppliers)
    col2.metric("Active Suppliers", int(active_suppliers))
    col3.metric("Inactive Suppliers", int(inactive_suppliers))

    st.divider()

    st.subheader("Search Suppliers")

    search = st.text_input(
        "Search by Supplier ID or Supplier Name"
    )

    filtered_df = suppliers_df.copy()

    if search:
        filtered_df = filtered_df[
            filtered_df["supplier_id"].astype(str).str.contains(
                search, case=False, na=False
            )
            |
            filtered_df["supplier_name"].astype(str).str.contains(
                search, case=False, na=False
            )
        ]

    st.subheader("Supplier Records")

    display_columns = [
        "supplier_id",
        "supplier_name",
        "contact_person",
        "phone",
        "email",
        "address",
        "account_status"
    ]

    st.dataframe(
        filtered_df[display_columns],
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    if filtered_df.empty:
        st.info("No suppliers match your search.")
        return

    supplier_options = filtered_df["supplier_id"].astype(str).tolist()

    selected_id = st.selectbox(
        "Select Supplier ID",
        supplier_options
    )

    supplier = suppliers_df[
        suppliers_df["supplier_id"].astype(str) == selected_id
    ].iloc[0]

    st.subheader("Edit Supplier Details")

    with st.form("edit_supplier_form"):

        supplier_name = st.text_input(
            "Supplier Name",
            value="" if pd.isna(supplier["supplier_name"]) else str(supplier["supplier_name"])
        )

        contact_person = st.text_input(
            "Contact Person",
            value="" if pd.isna(supplier["contact_person"]) else str(supplier["contact_person"])
        )

        phone = st.text_input(
            "Phone",
            value="" if pd.isna(supplier["phone"]) else str(supplier["phone"])
        )

        email = st.text_input(
            "Email",
            value="" if pd.isna(supplier["email"]) else str(supplier["email"])
        )

        address = st.text_area(
            "Address",
            value="" if pd.isna(supplier["address"]) else str(supplier["address"])
        )

        save_button = st.form_submit_button("Save Changes")

        if save_button:

            if not supplier_name.strip():
                st.error("Supplier name cannot be empty.")

            elif email.strip() and "@" not in email:
                st.error("Please enter a valid email address.")

            else:
                user_id = supplier["user_id"]

                if pd.isna(user_id):
                    user_id = None
                else:
                    user_id = int(user_id)

                success = update_supplier_details(
                    selected_id,
                    user_id,
                    supplier_name.strip(),
                    contact_person.strip(),
                    phone.strip(),
                    email.strip(),
                    address.strip()
                )

                if success:
                    st.success("Supplier details updated successfully!")
                    st.rerun()

    st.divider()

    st.subheader("Supplier Account Status")

    current_status = str(supplier["account_status"])

    if pd.isna(supplier["user_id"]):
        st.warning("This supplier has no linked login account.")

    elif current_status.lower() == "approved":

        st.write("Account Status: Active")

        if st.button("Deactivate Supplier Account"):
            success = update_supplier_status(
                int(supplier["user_id"]),
                "Inactive"
            )

            if success:
                st.success("Supplier account deactivated successfully!")
                st.rerun()

    elif current_status.lower() == "inactive":

        st.write("Account Status: Inactive")

        if st.button("Reactivate Supplier Account"):
            success = update_supplier_status(
                int(supplier["user_id"]),
                "Approved"
            )

            if success:
                st.success("Supplier account reactivated successfully!")
                st.rerun()

    else:
        st.info(f"Current account status: {current_status}")

    # Admin-only permanent deletion
    if is_admin:

        st.divider()

        st.subheader("Delete Supplier")

        st.warning(
            "Deleting a supplier permanently removes the supplier "
            "profile and linked login account, if available."
        )

        confirm_delete = st.checkbox(
            f"I confirm that I want to permanently delete supplier {selected_id}.",
            key=f"confirm_delete_supplier_{selected_id}"
        )

        if st.button(
            "Delete Supplier Permanently",
            type="primary",
            disabled=not confirm_delete
        ):

            user_id = supplier["user_id"]

            if pd.isna(user_id):
                user_id = None
            else:
                user_id = int(user_id)

            success = delete_supplier(selected_id, user_id)

            if success:
                st.success("Supplier and linked account deleted successfully!")
                st.rerun()
