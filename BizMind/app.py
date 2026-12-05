"""BizMind - AI Business Management & Decision Support System (frontend).

Run with:  py -m streamlit run app.py
"""

import streamlit as st

import auth
import components as ui
import database as db

# set_page_config must be the first Streamlit command.
st.set_page_config(
    page_title="BizMind | AI Business Management & Decision Support System",
    page_icon=str(ui.LOGO_PATH),
    layout="wide",
    initial_sidebar_state="collapsed",
)

from views import (  # noqa: E402
    admin_login,
    dashboard,
    employee_login,
    employee_register,
    manager_login,
    supplier_login,
    supplier_register,
)

ROLES = [
    {
        "key": "manager",
        "title": "Manager",
        "icon": "chart",
        "description": (
            "Monitor business performance, analyze reports, track operations, "
            "and receive AI-powered business recommendations."
        ),
        "button": "Continue as Manager",
    },
    {
        "key": "admin",
        "title": "Admin",
        "icon": "shield",
        "description": "Manage users, roles, permissions, and overall system settings.",
        "button": "Continue as Admin",
    },
    {
        "key": "employee",
        "title": "Employee",
        "icon": "briefcase",
        "description": (
            "Access daily business operations, record sales, update inventory, "
            "and mark attendance."
        ),
        "button": "Continue as Employee",
    },
    {
        "key": "supplier",
        "title": "Supplier",
        "icon": "truck",
        "description": "View purchase orders, manage order details, and update delivery status.",
        "button": "Continue as Supplier",
    },
]

LOGIN_VIEWS = {
    "manager": manager_login.render,
    "admin": admin_login.render,
    "employee": employee_login.render,
    "supplier": supplier_login.render,
}


REGISTER_VIEWS = {
    "register-employee": employee_register.render,
    "register-supplier": supplier_register.render,
}


def render_role_card(role: dict) -> None:
    """One role card: icon, title, description and a navigation button."""
    with st.container(key=f"role-card-{role['key']}"):
        st.markdown(
            f"""<div class="bm-card-icon"><img src="{ui.icon_data_uri(role["icon"])}" alt=""></div><h3 class="bm-card-title">{role["title"]}</h3><p class="bm-card-text">{role["description"]}</p>""",
            unsafe_allow_html=True,
        )
        st.button(
            role["button"],
            key=f"select-{role['key']}",
            type="primary",
            on_click=ui.go_to,
            args=(role["key"],),
            width="stretch",
        )


def render_welcome() -> None:
    ui.render_header()

    # Premium split hero: clear value proposition on the left, visual dashboard
    # preview on the right. This is a visual preview only; it does not invent live data.
    left, right = st.columns([1.12, 0.88], gap="large", vertical_alignment="center")
    with left:
        st.markdown(
            f"""
            <div class="bm-home-copy">
                <div class="bm-eyebrow"><span class="bm-eyebrow-dot"></span> INTELLIGENT BUSINESS MANAGEMENT</div>
                <h1 class="bm-hero-title">Run your business.<br><span>Think smarter.</span></h1>
                <p class="bm-hero-tagline">One platform. Every decision, clearer.</p>
                <p class="bm-hero-text">
                    Bring your business operations together, understand what is happening,
                    and make confident decisions with data-driven insights and AI support.
                </p>
                <div class="bm-feature-row">
                    <span>✦ AI-powered insights</span>
                    <span>↗ Business analytics</span>
                    <span>▦ Unified operations</span>
                </div>
                <p class="bm-hero-select">Choose your workspace to get started <span>↓</span></p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        st.markdown(
            """
            <div class="bm-preview-wrap">
                <div class="bm-preview-glow"></div>
                <div class="bm-preview">
                    <div class="bm-preview-top">
                        <div><span class="bm-preview-kicker">BIZMIND OVERVIEW</span><div class="bm-preview-heading">Business at a glance</div></div>
                        <span class="bm-live-pill"><i></i> SMART WORKSPACE</span>
                    </div>
                    <div class="bm-preview-stats">
                        <div class="bm-stat"><span class="bm-stat-label">SALES</span><b>Analytics</b><small>Understand performance</small><div class="bm-spark spark-one"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div></div>
                        <div class="bm-stat"><span class="bm-stat-label">INVENTORY</span><b>Stock insights</b><small>Stay ahead of demand</small><div class="bm-stock-track"><i></i></div></div>
                    </div>
                    <div class="bm-preview-bottom">
                        <div class="bm-insight-icon">✦</div>
                        <div><span class="bm-insight-label">AI BUSINESS INSIGHT</span><p>Turn operational data into your next smart move.</p></div>
                        <span class="bm-insight-arrow">↗</span>
                    </div>
                    <div class="bm-preview-foot"><span>SALES</span><span>INVENTORY</span><span>PEOPLE</span><span>SUPPLIERS</span></div>
                </div>
                <div class="bm-float-chip"><span>✦</span> Decisions, made clearer</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        '<div class="bm-roles-heading"><div><span class="bm-section-kicker">YOUR WORKSPACE</span><h2>How will you use BizMind?</h2></div><p>Select your role to continue securely.</p></div>',
        unsafe_allow_html=True,
    )

    for row in (ROLES[:2], ROLES[2:]):
        columns = st.columns(2, gap="large")
        for column, role in zip(columns, row):
            with column:
                render_role_card(role)

    ui.render_footer()


def main() -> None:
    ui.init_state()
    ui.load_css()

    # A signed-in user always lands on their own dashboard (role read from the database).
    if st.session_state.get("auth"):
        try:
            user = auth.current_user()
        except db.DatabaseError as exc:
            ui.render_db_error(str(exc))
            return
        if user:
            dashboard.render(user)
            return

    page = st.session_state.page
    if page not in LOGIN_VIEWS and page not in REGISTER_VIEWS:
        render_welcome()  # the homepage never needs the database
        return

    try:
        db.init_db()  # connects and creates the tables if they do not exist yet
    except db.DatabaseError as exc:
        ui.render_db_error(str(exc))
        return

    if page in LOGIN_VIEWS:
        LOGIN_VIEWS[page]()
    else:
        REGISTER_VIEWS[page]()


main()
