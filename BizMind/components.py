"""Shared UI helpers for BizMind: styling, branding, icons, navigation, login and registration layouts."""

from __future__ import annotations

import base64
import html
from functools import lru_cache
from pathlib import Path

import streamlit as st

import auth

BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"
LOGO_PATH = STATIC_DIR / "logo.png"
CSS_PATH = STATIC_DIR / "style.css"

BRAND_NAME = "BizMind"
BRAND_SUBTITLE = "AI Business Management & Decision Support System"
FOOTER_TEXT = "© 2026 BizMind. AI-Powered Business Management & Decision Support System."

PRIMARY = "#1769AA"
NAVY = "#12345A"

# --------------------------------------------------------------------------- #
# Icons (inline SVG stroke icons, delivered as data URIs)
# --------------------------------------------------------------------------- #
_ICON_PATHS = {
    "chart": (
        '<path d="M3 3v18h18"/><rect x="7" y="12" width="3" height="6" rx="0.6"/>'
        '<rect x="12" y="8" width="3" height="10" rx="0.6"/>'
        '<path d="M17 9l3-3m0 0h-2.4M20 6v2.4"/>'
    ),
    "shield": (
        '<path d="M12 3l7.5 3v5.5c0 4.6-3.1 8.1-7.5 9.5-4.4-1.4-7.5-4.9-7.5-9.5V6L12 3z"/>'
        '<circle cx="12" cy="11.5" r="2.2"/><path d="M12 13.7V16"/>'
    ),
    "briefcase": (
        '<rect x="3" y="7" width="18" height="13" rx="2.2"/>'
        '<path d="M9 7V5.6A1.6 1.6 0 0 1 10.6 4h2.8A1.6 1.6 0 0 1 15 5.6V7"/>'
        '<path d="M3 12.5h18"/><path d="M10.5 12.5v1.6h3v-1.6"/>'
    ),
    "truck": (
        '<path d="M2.5 6.5A1.5 1.5 0 0 1 4 5h9v11H2.5z"/>'
        '<path d="M13 9h4.2l3.3 3.6V16H13z"/>'
        '<circle cx="7" cy="17.5" r="2"/><circle cx="17" cy="17.5" r="2"/>'
    ),
}


def icon_data_uri(name: str, color: str = PRIMARY) -> str:
    """Return an <img>-ready data URI for one of the inline SVG icons."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
        f"{_ICON_PATHS[name]}</svg>"
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


# --------------------------------------------------------------------------- #
# Styling and branding
# --------------------------------------------------------------------------- #
def load_css() -> None:
    """Inject static/style.css into the page."""
    css = CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


@lru_cache(maxsize=1)
def logo_data_uri() -> str:
    """Return the original logo as a base64 data URI (the file itself is never modified)."""
    return "data:image/png;base64," + base64.b64encode(LOGO_PATH.read_bytes()).decode()


def logo_html(size: int, css_class: str = "") -> str:
    """Original logo inside a square white tile; object-fit keeps its proportions intact."""
    return (
        f'<div class="bm-logo {css_class}" style="width:{size}px;height:{size}px;">'
        f'<img src="{logo_data_uri()}" alt="BizMind logo"></div>'
    )


def render_header() -> None:
    """Top branding bar: logo, brand name and subtitle."""
    st.markdown(
        f"""<div class="bm-header"><div class="bm-header-inner">{logo_html(52, "bm-logo-sm")}<div class="bm-brand"><span class="bm-brand-name">{BRAND_NAME}</span><span class="bm-brand-sub">{BRAND_SUBTITLE}</span></div></div></div>""",
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    st.markdown(f'<div class="bm-footer">{FOOTER_TEXT}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Navigation (Streamlit session state)
# --------------------------------------------------------------------------- #
PAGES = (
    "welcome", "manager", "admin", "employee", "supplier",
    "register-employee", "register-supplier",
)  # "dashboard" is only reachable through a real login (see auth.login)


def init_state() -> None:
    if "page" not in st.session_state:
        st.session_state.page = "welcome"
    if "selected_role" not in st.session_state:
        st.session_state.selected_role = None


def go_to(page: str) -> None:
    """Button callback: switch page and remember the selected role."""
    if page not in PAGES:
        page = "welcome"
    st.session_state.page = page
    st.session_state.selected_role = None if page == "welcome" else page.replace("register-", "")


# --------------------------------------------------------------------------- #
# Shared login layout (each role page in views/ calls this)
# --------------------------------------------------------------------------- #
def _card_intro(role_key: str, role_label: str, icon: str, pill: str, heading: str, subtitle: str) -> None:
    st.markdown(
        f"""<div class="bm-role-pill"><img src="{icon_data_uri(icon, NAVY)}" alt=""><span>{pill}</span></div><h1 class="bm-login-title">{heading}</h1><p class="bm-login-sub">{subtitle}</p>""",
        unsafe_allow_html=True,
    )


def _back_home(role_key: str) -> None:
    st.button(
        "\u2190 Back to Home",
        key=f"{role_key}-back",
        on_click=go_to,
        args=("welcome",),
        width="stretch",
    )


def render_db_error(message: str) -> None:
    """Friendly full-page notice when MySQL cannot be reached (the homepage never needs it)."""
    render_header()
    _, centre, _ = st.columns([0.7, 1.5, 0.7])
    with centre:
        st.error(f"BizMind cannot reach its database. {message}")
        st.caption("If you are the developer, check the [mysql] settings in .streamlit/secrets.toml.")
        st.button("\u2190 Back to Home", key="dberr-back", on_click=go_to, args=("welcome",), width="stretch")
    render_footer()


def render_login_page(
    role_key: str,
    role_label: str,
    icon: str,
    heading: str,
    subtitle: str,
    register_label: str | None = None,
) -> None:
    """Role-specific login page backed by MySQL. ``register_label`` adds a sign-up link (Employee/Supplier only)."""
    render_header()

    _, centre, _ = st.columns([0.7, 1.5, 0.7])
    with centre:
        st.markdown(
            f'<div class="bm-login-logo">{logo_html(112, "bm-logo-lg")}</div>',
            unsafe_allow_html=True,
        )

        with st.container(key=f"login-card-{role_key}"):
            _card_intro(role_key, role_label, icon, f"{role_label} Login", heading, subtitle)

            with st.form(key=f"login-form-{role_key}", border=False):
                email = st.text_input(
                    "Email",
                    placeholder="Enter your registered email",
                    key=f"{role_key}-username",
                )
                password = st.text_input(
                    "Password",
                    type="password",  # includes Streamlit's built-in show / hide toggle
                    placeholder="Enter your password",
                    key=f"{role_key}-password",
                )
                submitted = st.form_submit_button(
                    f"Login as {role_label}", type="primary", width="stretch"
                )

            if submitted:
                try:
                    user = auth.authenticate(email, password, role_key)
                except auth.AuthError as exc:
                    st.error(str(exc))
                except auth.DatabaseError as exc:
                    st.error(f"Login is temporarily unavailable. {exc}")
                else:
                    auth.login(user)
                    st.rerun()

            if st.button("Forgot password?", key=f"{role_key}-forgot", type="tertiary"):
                st.info("Passwords are reset by a BizMind administrator. Please contact your administrator.")

            if register_label:
                st.button(
                    register_label,
                    key=f"{role_key}-register-link",
                    on_click=go_to,
                    args=(f"register-{role_key}",),
                    width="stretch",
                )

        _back_home(role_key)

    render_footer()


# --------------------------------------------------------------------------- #
# Shared self-registration layout (Employee and Supplier only)
# --------------------------------------------------------------------------- #
def render_register_page(role_key: str, role_label: str, icon: str, heading: str, subtitle: str) -> None:
    render_header()
    _, centre, _ = st.columns([0.7, 1.5, 0.7])
    with centre:
        st.markdown(
            f'<div class="bm-login-logo">{logo_html(112, "bm-logo-lg")}</div>',
            unsafe_allow_html=True,
        )
        with st.container(key=f"login-card-register-{role_key}"):
            _card_intro(role_key, role_label, icon, f"{role_label} Registration", heading, subtitle)

            done_key = f"registered-{role_key}"
            if st.session_state.get(done_key):
                st.success(f"Your {role_label} account was created. You can now log in.")
                st.button(
                    f"Go to {role_label} Login",
                    key=f"{role_key}-to-login",
                    type="primary",
                    on_click=lambda: (st.session_state.pop(done_key, None), go_to(role_key)),
                    width="stretch",
                )
            else:
                with st.form(key=f"register-form-{role_key}", border=False):
                    name = st.text_input("Full name", placeholder="Enter your full name", key=f"{role_key}-reg-name")
                    email = st.text_input("Email", placeholder="Enter your email", key=f"{role_key}-reg-email")
                    password = st.text_input(
                        "Password", type="password",
                        placeholder="At least 8 characters, with a letter and a number",
                        key=f"{role_key}-reg-password",
                    )
                    confirm = st.text_input(
                        "Confirm password", type="password",
                        placeholder="Re-enter your password", key=f"{role_key}-reg-confirm",
                    )
                    submitted = st.form_submit_button(
                        f"Create {role_label} Account", type="primary", width="stretch"
                    )
                if submitted:
                    try:
                        auth.register_public(role_key, name, email, password, confirm)
                    except auth.AuthError as exc:
                        st.error(str(exc))
                    except auth.DatabaseError as exc:
                        st.error(f"Registration is temporarily unavailable. {exc}")
                    else:
                        st.session_state[done_key] = True
                        st.rerun()

                st.button(
                    f"Already registered? {role_label} Login",
                    key=f"{role_key}-reg-to-login",
                    type="tertiary",
                    on_click=go_to,
                    args=(role_key,),
                )
        _back_home(role_key)
    render_footer()


# --------------------------------------------------------------------------- #
# Dashboard shell (shared by all four role dashboards)
# --------------------------------------------------------------------------- #
def render_dashboard_header(user: dict, role_label: str, icon: str) -> None:
    render_header()
    left, right = st.columns([3, 1], vertical_alignment="center")
    with left:
        st.markdown(
            f"""<div class="bm-user-bar"><div class="bm-role-pill"><img src="{icon_data_uri(icon, NAVY)}" alt=""><span>{role_label}</span></div><div><div class="bm-user-name">{html.escape(user["full_name"])}</div><div class="bm-user-meta">Signed in as {html.escape(role_label)} \u00b7 {html.escape(user["email"])}</div></div></div>""",
            unsafe_allow_html=True,
        )
    with right:
        st.button("Logout", key="logout", type="primary", on_click=auth.logout, width="stretch")
