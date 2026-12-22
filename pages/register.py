
import streamlit as st
import mysql.connector
import hashlib
import secrets
import os

from pathlib import Path
from dotenv import load_dotenv

# Locate and load the main project's .env file
PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env", override=True)

# Import database connection after loading .env
from database.db_connection import get_connection


st.set_page_config(
    page_title="VentureMind - Registration",
    page_icon="📈",
    layout="centered"
)


def hash_password(password):
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        600000
    ).hex()

    return f"pbkdf2_sha256${salt}${password_hash}"


st.title("📈 VentureMind")

st.subheader(
    "AI-Based Business Management and Decision Support System"
)

st.divider()

st.header("Create Your Account")

st.write("**Register to get started with VentureMind.**")


role = st.selectbox(
    "Select Your Role",
    ["Admin", "Manager", "Employee", "Supplier"]
)


with st.form("registration_form"):

    if role == "Supplier":
        supplier_id = st.text_input("Supplier ID")
        full_name = st.text_input("Supplier / Company Name")
        contact_person = st.text_input("Contact Person")
    else:
        supplier_id = ""
        full_name = st.text_input("Full Name")
        contact_person = ""

    email = st.text_input("Email Address")
    username = st.text_input("Username")
    phone = st.text_input("Phone Number")

    admin_secret = ""
    department = ""
    employee_id = ""
    address = ""

    if role == "Admin":
        admin_secret = st.text_input(
            "Admin Setup Code",
            type="password"
        )

    elif role == "Manager":
        department = st.text_input("Department")

    elif role == "Employee":
        employee_id = st.text_input("Employee ID")
        department = st.text_input("Department")

    elif role == "Supplier":
        address = st.text_area("Address")

    password = st.text_input(
        "Password",
        type="password"
    )

    confirm_password = st.text_input(
        "Confirm Password",
        type="password"
    )

    register_button = st.form_submit_button(
        "Register",
        type="primary",
        use_container_width=True
    )


if register_button:

    if not full_name.strip() or not email.strip() or not username.strip() or not phone.strip():
        st.error("Please fill in all required fields.")

    elif role == "Admin" and username.strip() != "venture_admin":
        st.error("The initial Admin username must be venture_admin.")

    elif role == "Admin" and not os.getenv("VENTUREMIND_ADMIN_SETUP_CODE"):
        st.error("Admin setup code is missing from your .env file.")

    elif role == "Admin" and not secrets.compare_digest(
        admin_secret,
        os.getenv("VENTUREMIND_ADMIN_SETUP_CODE", "")
    ):
        st.error("Incorrect Admin setup code.")

    elif role == "Manager" and not department.strip():
        st.error("Please enter your Department.")

    elif role == "Employee" and (
        not employee_id.strip() or not department.strip()
    ):
        st.error("Please enter your Employee ID and Department.")

    elif role == "Supplier" and (
        not supplier_id.strip() or not contact_person.strip() or not address.strip()
    ):
        st.error("Please enter Supplier ID, Contact Person and Address.")

    elif not password or not confirm_password:
        st.error("Please enter and confirm your password.")

    elif len(password) < 8:
        st.error("Password must contain at least 8 characters.")

    elif password != confirm_password:
        st.error("Passwords do not match.")

    else:

        connection = None
        cursor = None

        try:

            connection = get_connection()

            if connection is None:
                st.error("Could not connect to the database.")

            else:

                cursor = connection.cursor()

                if role == "Admin":

                    cursor.execute("""
                        SELECT COUNT(*)
                        FROM users
                        WHERE LOWER(role) = 'admin'
                    """)

                    admin_count = cursor.fetchone()[0]

                    if admin_count > 0:

                        st.error(
                            "An Admin account already exists. "
                            "Initial Admin registration is closed."
                        )

                    else:

                        password_hash = hash_password(password)

                        cursor.execute("""
                            INSERT INTO users
                            (username, email, password_hash, role,
                             account_status)
                            VALUES (%s, %s, %s, %s, %s)
                        """, (
                            "venture_admin",
                            email.strip().lower(),
                            password_hash,
                            "admin",
                            "Approved"
                        ))

                        connection.commit()

                        st.success(
                            "Initial Admin account created successfully!"
                        )

                        st.info(
                            "You can now log in using venture_admin "
                            "and your password."
                        )

                else:

                    password_hash = hash_password(password)

                    # Create the user account
                    cursor.execute("""
                        INSERT INTO users
                        (username, email, password_hash, role)
                        VALUES (%s, %s, %s, %s)
                    """, (
                        username.strip(),
                        email.strip().lower(),
                        password_hash,
                        role.lower()
                    ))

                    # Get automatically generated user ID
                    user_id = cursor.lastrowid

                    # Save Employee Details
                    if role == "Employee":

                        cursor.execute("""
                            INSERT INTO employees
                            (employee_id, employee_name, email, phone,
                             department, user_id)
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """, (
                            employee_id.strip(),
                            full_name.strip(),
                            email.strip().lower(),
                            phone.strip(),
                            department.strip(),
                            user_id
                        ))

                    # Save Supplier Details
                    elif role == "Supplier":

                        cursor.execute("""
                            INSERT INTO suppliers
                            (supplier_id, supplier_name, contact_person,
                             phone, email, address, user_id)
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """, (
                            supplier_id.strip(),
                            full_name.strip(),
                            contact_person.strip(),
                            phone.strip(),
                            email.strip().lower(),
                            address.strip(),
                            user_id
                        ))

                    connection.commit()

                    st.success("Registration completed successfully!")

                    if role in ["Employee", "Supplier"]:
                        st.info(
                            "Your account is Pending Manager approval."
                        )
                    else:
                        st.info(
                            "Your account is Pending Admin approval."
                        )

        except mysql.connector.IntegrityError:

            if connection:
                connection.rollback()

            st.error(
                "Registration failed. The username, email, "
                "Employee ID or Supplier ID may already exist."
            )

        except mysql.connector.Error as error:

            if connection:
                connection.rollback()

            st.error("Database error occurred.")
            print("Registration database error:", error)

        except Exception as error:

            if connection:
                connection.rollback()

            st.error("Something went wrong during registration.")
            print("Registration error:", error)

        finally:

            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()


st.divider()

st.write("**Already have an account?**")

if st.button("Go to Login", use_container_width=True):
    st.switch_page("pages/login.py")


st.divider()

st.caption("© 2026 VentureMind. All Rights Reserved.")
