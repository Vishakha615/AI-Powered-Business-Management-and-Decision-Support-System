"""Supplier login page (database-backed)."""

from components import render_login_page


def render() -> None:
    render_login_page(
        role_key="supplier",
        role_label="Supplier",
        icon="truck",
        heading="Welcome Back, Supplier!",
        subtitle="Login to manage your orders and deliveries.",
        register_label="Create Supplier Account",
    )
