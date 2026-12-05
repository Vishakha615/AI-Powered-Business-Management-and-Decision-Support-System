"""Employee login page (database-backed)."""

from components import render_login_page


def render() -> None:
    render_login_page(
        role_key="employee",
        role_label="Employee",
        icon="briefcase",
        heading="Welcome Back, Employee!",
        subtitle="Login to access your daily business workspace.",
        register_label="Create Employee Account",
    )
