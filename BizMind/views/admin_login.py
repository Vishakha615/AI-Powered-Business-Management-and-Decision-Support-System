"""Admin login page (database-backed)."""

from components import render_login_page


def render() -> None:
    render_login_page(
        role_key="admin",
        role_label="Admin",
        icon="shield",
        heading="Welcome Back, Admin!",
        subtitle="Login to manage your BizMind system.",
    )
