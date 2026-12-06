
import streamlit as st
import mysql.connector
import hashlib
import hmac

from database.db_connection import get_connection


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="BizMind - Login",
    page_icon="📈",
    layout="centered"
)


# --------------------------------------------------
# SESSION STATE INITIALIZATION
# --------------------------------------------------

if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if "username" not in st.session_state:
    st.session_state["username"] = None

if "role" not in st.session_state:
    st.session_state["role"] = None


# --------------------------------------------------
# PASSWORD VERIFICATION
# --------------------------------------------------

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

    except (ValueError, AttributeError, TypeError):
        return False


# --------------------------------------------------
# DASHBOARD NAVIGATION
# --------------------------------------------------

def navigate_to_dashboard(role):

    dashboard_pages = {
        "admin": "pages/admin.py",
        "manager": "pages/manager.py",
        "employee": "pages/employee.py",
        "supplier": "pages/supplier.py"
    }

    page = dashboard_pages.get(role.strip().lower())

    if page:
        st.switch_page(page)
    else:
        st.error("Invalid user role. Please contact Admin.")


# --------------------------------------------------
# PROJECT BRANDING
# --------------------------------------------------

st.title("📈 BizMind")

st.subheader(
    "AI Business Management and Decision Support System"
)

st.divider()


# --------------------------------------------------
# LOGIN SECTION
# --------------------------------------------------

st.header("Login")

st.write("Welcome back! Please enter your login details.")


# --------------------------------------------------
# LOGIN FORM
# --------------------------------------------------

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


# --------------------------------------------------
# LOGIN PROCESSING
# --------------------------------------------------

if login_button:

    username = username.strip()
    password = password.strip()

    if not username or not password:

        st.error("Please enter both username and password.")

    else:

        connection = None
        cursor = None

        try:

            # DATABASE CONNECTION

            connection = get_connection()

            if connection is None or not connection.is_connected():

                st.error("Could not connect to the database.")

            else:

                cursor = connection.cursor()

                # FETCH USER DETAILS

                query = """
                    SELECT
                        username,
                        password_hash,
                        role,
                        account_status
                    FROM users
                    WHERE username = %s OR email = %s
                    LIMIT 1
                """

                cursor.execute(
                    query,
                    (
                        username,
                        username.lower()
                    )
                )

                user = cursor.fetchone()

                # CHECK USER EXISTS

                if user is None:

                    st.error("Invalid username or password.")

                else:

                    db_username = user[0]
                    stored_hash = user[1]
                    db_role = user[2]
                    account_status = user[3]

                    # CHECK PASSWORD

                    if not verify_password(password, stored_hash):

                        st.error("Invalid username or password.")

                    # CHECK ROLE

                    elif not db_role:

                        st.error("Invalid role stored in database.")

                    elif str(db_role).strip().lower() != role.lower():

                        st.error(
                            "The selected role does not match your account."
                        )

                    # CHECK ACCOUNT STATUS

                    elif (
                        not account_status
                        or str(account_status).strip().lower() != "approved"
                    ):

                        st.warning(
                            "Your account is pending Admin approval. "
                            "You cannot log in yet."
                        )

                    # LOGIN SUCCESSFUL

                    else:

                        st.session_state["logged_in"] = True
                        st.session_state["username"] = db_username
                        st.session_state["role"] = db_role

                        st.success("Login successful!")

                        # NAVIGATE TO DASHBOARD

                        navigate_to_dashboard(db_role)

        except mysql.connector.Error as error:

            st.error("Database connection or query error.")

            # DEVELOPMENT DEBUGGING
            st.exception(error)

        except Exception as error:

            st.error("Something went wrong during login.")

            # DEVELOPMENT DEBUGGING
            st.exception(error)

        finally:

            if cursor is not None:

                try:
                    cursor.close()
                except Exception:
                    pass

            if connection is not None:

                try:
                    connection.close()
                except Exception:
                    pass


# --------------------------------------------------
# LOGGED-IN USER DETAILS
# --------------------------------------------------

if st.session_state["logged_in"]:

    st.divider()

    st.write(
        "**Currently logged in as:**",
        st.session_state["username"]
    )

    st.write(
        "**Role:**",
        st.session_state["role"]
    )

    if st.button("Logout", use_container_width=True):

        st.session_state["logged_in"] = False
        st.session_state["username"] = None
        st.session_state["role"] = None

        st.rerun()


st.divider()


# --------------------------------------------------
# FORGOT PASSWORD
# --------------------------------------------------

st.write("**Forgot your password?**")

if st.button("Forgot Password"):

    st.info(
        "Password recovery functionality will be added later."
    )


# --------------------------------------------------
# REGISTRATION
# --------------------------------------------------

st.write("**Don't have an account?**")

if st.button("Register", use_container_width=True):

    st.switch_page("pages/register.py")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "© 2026 BizMind. All Rights Reserved."
)
