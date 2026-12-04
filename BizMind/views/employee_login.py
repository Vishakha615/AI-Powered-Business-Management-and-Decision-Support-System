"""Employee login page (frontend only)."""

from components import render_login_page


def render() -> None:
    render_login_page(
        role_key="employee",
        role_label="Employee",
        icon="briefcase",
        heading="Welcome Back, Employee!",
        subtitle="Login to access your daily business workspace.",
    )
