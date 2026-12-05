"""Role dashboards. Every render re-checks authentication and role against the database."""

from __future__ import annotations

import streamlit as st

import auth
import components as ui
from views import admin_users

# Placeholder content only restates what each role card on the homepage already promises.
PLACEHOLDERS = {
    "manager": (
        "chart",
        "Manager Dashboard",
        ["Business performance", "Reports and analytics", "Operations tracking", "AI business recommendations"],
    ),
    "employee": (
        "briefcase",
        "Employee Workspace",
        ["Record sales", "Update inventory", "Mark attendance"],
    ),
    "supplier": (
        "truck",
        "Supplier Portal",
        ["Purchase orders", "Order details", "Delivery status"],
    ),
}
ICONS = {"admin": "shield", "manager": "chart", "employee": "briefcase", "supplier": "truck"}


def _render_placeholder(role: str) -> None:
    _, title, areas = PLACEHOLDERS[role]
    st.markdown(f'<h2 class="bm-dash-title">{title}</h2>', unsafe_allow_html=True)
    st.info("This workspace is being built. The areas below are planned and are not available yet.")
    cols = st.columns(2, gap="large")
    for i, area in enumerate(areas):
        with cols[i % 2]:
            with st.container(key=f"dash-card-{role}-{i}"):
                st.markdown(
                    f'<h3 class="bm-card-title">{area}</h3><p class="bm-card-text">Coming soon.</p>',
                    unsafe_allow_html=True,
                )


def render(user: dict) -> None:
    """Show the dashboard for the signed-in user's database role."""
    role = user["role"]
    # Defence in depth: authorise again for exactly this role, straight from the database.
    user = auth.require_role(role)
    ui.render_dashboard_header(user, auth.ROLE_LABELS[role], ICONS[role])
    if role == "admin":
        admin_users.render(user)
    else:
        _render_placeholder(role)
    ui.render_footer()
