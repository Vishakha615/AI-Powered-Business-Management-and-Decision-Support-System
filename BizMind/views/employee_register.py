"""Employee self-registration page. The role is fixed to Employee by this page."""

from components import render_register_page


def render() -> None:
    render_register_page(
        role_key="employee",
        role_label="Employee",
        icon="briefcase",
        heading="Create Employee Account",
        subtitle="Register to access your daily business workspace.",
    )
