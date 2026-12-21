
import streamlit as st
import mysql.connector
import hashlib
import hmac

from database.db_connection import get_connection


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="BizMind | Login",
    page_icon="💠",
    layout="centered"
)


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown("""
<style>

/* Main background */
.stApp {
    background: linear-gradient(
        135deg,
        #EAF3FF 0%,
        #F5F8FF 45%,
        #E5EEFF 100%
    );
}

/* Main content width */
.block-container {
    max-width: 650px;
    padding-top: 3rem;
    padding-bottom: 2rem;
}

/* Hide default Streamlit header */
header[data-testid="stHeader"] {
    background: transparent;
}

/* Main branding */
.brand-title {
    color: #163B72;
    font-size: 42px;
    font-weight: 800;
    text-align: center;
    letter-spacing: 1px;
    margin-bottom: 2px;
}

.brand-subtitle {
    color: #64748B;
    text-align: center;
    font-size: 14px;
    line-height: 1.6;
}

/* Login heading */
.login-heading {
    color: #163B72;
    font-size: 28px;
    font-weight: 750;
    margin-bottom: 4px;
}

.login-description {
    color: #64748B;
    font-size: 14px;
}

/* Form card */
div[data-testid="stForm"] {
    background: #FFFFFF;
    border: 1px solid #D8E6FA;
    border-radius: 18px;
    padding: 28px;
    box-shadow: 0 10px 35px rgba(37, 99, 235, 0.09);
}

/* Input labels */
label {
    color: #243B5A !important;
    font-weight: 600 !important;
}

/* Input fields */
div[data-baseweb="input"] {
    background-color: #F8FAFF;
    border: 1px solid #D5E3F5;
    border-radius: 9px;
}

div[data-baseweb="input"]:focus-within {
    border: 1px solid #2563EB;
    box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.12);
}

/* Select box */
div[data-baseweb="select"] > div {
    background-color: #F8FAFF;
    border: 1px solid #D5E3F5;
    border-radius: 9px;
}

/* Buttons */
.stButton > button,
.stFormSubmitButton > button {
    background: #2563EB;
    color: white;
    border: none;
    border-radius: 9px;
    font-weight: 650;
    padding: 10px;
    transition: 0.2s ease;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: #163B72;
    color: white;
    border: none;
}

/* Divider */
hr {
    border-color: #DCE8F8;
}

/* Footer */
.footer-text {
    text-align: center;
    color: #8493A8;
    font-size: 12px;
    padding-top: 10px;
}

/* Small branding badge */
.brand-icon {
    background: #DBEAFE;
    color: #1D4ED8;
    border-radius: 15px;
    padding: 12px;
    font-size: 30px;
    display: inline-block;
}

</style>
""", unsafe_allow_html=True)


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
# BRANDING
# --------------------------------------------------

st.markdown("""
<div style="text-align:center; margin-bottom:25px;">

    <div class="brand-icon">💠</div>

    <div class="brand-title">
        BizMind
    </div>

    <div class="brand-subtitle">
        AI Business Management and<br>
        Decision Support System
    </div>

</div>
""", unsafe_allow_html=True)


# --------------------------------------------------
# LOGIN CARD
# --------------------------------------------------

with st.container(border=True):

    st.markdown(
        '<div class="login-heading">Welcome Back 👋</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="login-description">'
        'Sign in to access your BizMind workspace.'
        '</div>',
        unsafe_allow_html=True
    )

    st.write("")

    # LOGIN FORM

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
            "Login As",
            [
                "Admin",
                "Manager",
                "Employee",
                "Supplier"
            ]
        )

        st.write("")

        login_button = st.form_submit_button(
            "Sign In  →",
            type="primary",
            use_container_width=True
        )


    # --------------------------------------------------
    # LOGIN PROCESSING
    # --------------------------------------------------

    if login_button:

        username = username.strip()

        if not username or not password:

            st.error(
                "Please enter both username and password."
            )

        else:

            connection = None
            cursor = None

            try:

                connection = get_connection()

                if connection is None or not connection.is_connected():

                    st.error("Could not connect to the database.")

                else:

                    cursor = connection.cursor()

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
                        (username, username.lower())
                    )

                    user = cursor.fetchone()

                    if user is None:

                        st.error("Invalid username or password.")

                    else:

                        db_username = user[0]
                        stored_hash = user[1]
                        db_role = user[2]
                        account_status = user[3]

                        if not verify_password(
                            password,
                            stored_hash
                        ):

                            st.error(
                                "Invalid username or password."
                            )

                        elif not db_role:

                            st.error(
                                "Invalid role stored in database."
                            )

                        elif str(db_role).strip().lower() != role.lower():

                            st.error(
                                "The selected role does not match your account."
                            )

                        elif (
                            not account_status
                            or str(account_status).strip().lower()
                            != "approved"
                        ):

                            st.warning(
                                "Your account is pending Admin approval."
                            )

                        else:

                            st.session_state["logged_in"] = True
                            st.session_state["username"] = db_username
                            st.session_state["role"] = db_role

                            st.success("Login successful!")

                            navigate_to_dashboard(db_role)

            except mysql.connector.Error as error:

                st.error("Database connection or query error.")
                st.exception(error)

            except Exception as error:

                st.error("Something went wrong during login.")
                st.exception(error)

            finally:

                if cursor is not None:
                    cursor.close()

                if connection is not None:
                    connection.close()


# --------------------------------------------------
# FORGOT PASSWORD
# --------------------------------------------------

st.markdown(
    '<div style="text-align:center; color:#64748B;'
    'font-size:14px; margin-top:12px;">'
    'Forgot your password?'
    '</div>',
    unsafe_allow_html=True
)

if st.button(
    "Reset Password",
    use_container_width=True
):

    st.info(
        "Password recovery functionality will be added later."
    )


# --------------------------------------------------
# REGISTRATION
# --------------------------------------------------

st.markdown(
    '<div style="text-align:center; color:#64748B;'
    'font-size:14px; margin-top:15px;">'
    "Don't have an account? Create one below."
    '</div>',
    unsafe_allow_html=True
)

if st.button(
    "Create New Account",
    use_container_width=True
):

    st.switch_page("pages/register.py")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("""
<div class="footer-text">
    © 2026 BizMind. All Rights Reserved.<br>
    Intelligent Decisions. Smarter Business.
</div>
""", unsafe_allow_html=True)
