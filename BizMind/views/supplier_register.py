"""Supplier self-registration page. The role is fixed to Supplier by this page."""

from components import render_register_page


def render() -> None:
    render_register_page(
        role_key="supplier",
        role_label="Supplier",
        icon="truck",
        heading="Create Supplier Account",
        subtitle="Register to manage your orders and deliveries.",
    )
