
import streamlit as st
import mysql.connector
import hashlib
import hmac

from database.db_connection import get_connection


st.set_page_config(
    page_title="VentureMind - Login",
    page_icon="📈",
    layout="centered"
)


# Password Verification
def verify_password(password, stored_hash):

    try:
        algorithm, salt, original_hash = stored_hash.split("$")

        if algorithm != "pbkdf2_sha256":
            return False

        entered_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            600000
        ).hex()

        return hmac.compare_digest(
            entered_hash,
            original_hash
        )

    except (ValueError, AttributeError):
        return False


# Project Branding
st.title("📈 VentureMind")

st.subheader(
    "AI-Based Business Management and Decision Support System"
)

st.divider()


# Login Section
st.header("Login")

st.write("**Welcome back! Please enter your login details.**")


# Login Form
with st.form("login_form"):

    username = st.text_input(
        "Email or Username",
        placeholder="Enter your email or username"
    )

    password = st.text_input(
        "Password",
        type="password",
        placeholder="Enter your password"
    )

    role = st.selectbox(
        "Select Your Role",
        ["Admin", "Manager", "Employee", "Supplier"]
    )

    login_button = st.form_submit_button(
        "Login",
        type="primary",
        use_container_width=True
    )


# Login Processing
if login_button:

    if not username or not password:

        st.error("Please enter both username and password.")

    else:

        connection = None
        cursor = None

        try:

            connection = get_connection()

            if connection is None:

                st.error("Could not connect to the database.")

            else:

                cursor = connection.cursor()

                query = """
                    SELECT username, password_hash, role, account_status
                    FROM users
                    WHERE username = %s OR email = %s
                """

                cursor.execute(
                    query,
                    (username.strip(), username.strip().lower())
                )

                user = cursor.fetchone()

                if user is None:

                    st.error("Invalid username or password.")

                else:

                    db_username = user[0]
                    stored_hash = user[1]
                    db_role = user[2]
                    account_status = user[3]

                    if db_role.lower() != role.lower():

                        st.error(
                            "The selected role does not match your account."
                        )

                    elif not verify_password(password, stored_hash):

                        st.error("Invalid username or password.")

                    elif (account_status or "").lower() != "approved":

                        st.warning(
                            "Your account is pending Admin approval. "
                            "You cannot log in yet."
                        )

                    else:

                        st.session_state["logged_in"] = True
                        st.session_state["username"] = db_username
                        st.session_state["role"] = db_role

                        st.success("Login successful!")

                        # Role-Based Dashboard Navigation
                        if db_role.lower() == "admin":

                            st.switch_page("pages/admin.py")

                        elif db_role.lower() == "manager":

                             st.switch_page("pages/manager.py")

                        elif db_role.lower() == "employee":

                             st.switch_page("pages/employee.py")

                        elif db_role.lower() == "supplier":

                             st.switch_page("pages/supplier"
                             ".py")
                        
        except mysql.connector.Error as error:

            st.error("Database connection or login error.")
            print("Login database error:", error)

        except Exception as error:

            st.error("Something went wrong during login.")
            print("Login error:", error)

        finally:

            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()


# Display Logged-In User
if st.session_state.get("logged_in", False):

    st.divider()

    st.write(
        "**Currently logged in as:**",
        st.session_state["username"]
    )

    if st.button("Logout"):

        st.session_state["logged_in"] = False
        st.session_state.pop("username", None)
        st.session_state.pop("role", None)

        st.rerun()


st.divider()


# Forgot Password
st.write("**Forgot your password?**")

if st.button("Forgot Password"):

    st.info("Password recovery functionality will be added later.")


# Registration
st.write("**Don't have an account?**")

if st.button("Register", use_container_width=True):

    st.switch_page("pages/register.py")


st.divider()

st.caption("© 2026 VentureMind. All Rights Reserved.")
