"""Shared UI helpers for BizMind: styling, branding, icons, navigation and the login layout."""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st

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
PAGES = ("welcome", "manager", "admin", "employee", "supplier")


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
    st.session_state.selected_role = None if page == "welcome" else page


# --------------------------------------------------------------------------- #
# Shared login layout (each role page in views/ calls this)
# --------------------------------------------------------------------------- #
def render_login_page(
    role_key: str,
    role_label: str,
    icon: str,
    heading: str,
    subtitle: str,
) -> None:
    """Render a role-specific login page. Frontend only: no authentication happens here."""
    render_header()

    _, centre, _ = st.columns([0.7, 1.5, 0.7])
    with centre:
        st.markdown(
            f'<div class="bm-login-logo">{logo_html(112, "bm-logo-lg")}</div>',
            unsafe_allow_html=True,
        )

        with st.container(key=f"login-card-{role_key}"):
            st.markdown(
                f"""<div class="bm-role-pill"><img src="{icon_data_uri(icon, NAVY)}" alt=""><span>{role_label} Login</span></div><h1 class="bm-login-title">{heading}</h1><p class="bm-login-sub">{subtitle}</p>""",
                unsafe_allow_html=True,
            )

            with st.form(key=f"login-form-{role_key}", border=False):
                username = st.text_input(
                    "Email / Username",
                    placeholder="Enter your email or username",
                    key=f"{role_key}-username",
                )
                password = st.text_input(
                    "Password",
                    type="password",  # includes Streamlit's built-in show / hide toggle
                    placeholder="Enter your password",
                    key=f"{role_key}-password",
                )
                st.checkbox("Remember me", key=f"{role_key}-remember")
                submitted = st.form_submit_button(
                    f"Login as {role_label}", type="primary", width="stretch"
                )

            if submitted:
                if not username.strip() or not password:
                    st.warning("Enter both your email / username and your password.")
                else:
                    st.info("Frontend demonstration: Authentication will be connected later.")

            if st.button("Forgot password?", key=f"{role_key}-forgot", type="tertiary"):
                st.info(
                    "Frontend demonstration: Password recovery will be connected "
                    "together with authentication."
                )

        st.button(
            "← Back to Role Selection",
            key=f"{role_key}-back",
            on_click=go_to,
            args=("welcome",),
            width="stretch",
        )

    render_footer()
