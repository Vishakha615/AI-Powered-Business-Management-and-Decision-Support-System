"""Manager login page (frontend only)."""

from components import render_login_page


def render() -> None:
    render_login_page(
        role_key="manager",
        role_label="Manager",
        icon="chart",
        heading="Welcome Back, Manager!",
        subtitle="Login to access your business intelligence dashboard.",
    )
