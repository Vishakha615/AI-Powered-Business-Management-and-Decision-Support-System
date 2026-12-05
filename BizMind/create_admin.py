"""Create the FIRST BizMind admin account from the command line.

    py create_admin.py

Uses the same database settings as the app (.streamlit/secrets.toml or BIZMIND_DB_* variables).
The password is typed at a hidden prompt, so it never appears in code, history or Git.
Refuses to run if an admin already exists - further accounts are created in the Admin dashboard.
"""

from __future__ import annotations

import getpass
import sys
import tomllib
from pathlib import Path

SECRETS = Path(__file__).parent / ".streamlit" / "secrets.toml"


def _load_secrets_into_streamlit() -> None:
    """database.py reads st.secrets; point Streamlit at the project's secrets file."""
    if not SECRETS.exists():
        return
    import streamlit as st
    from streamlit.runtime.secrets import secrets_singleton

    secrets_singleton._secrets = tomllib.loads(SECRETS.read_text(encoding="utf-8"))  # type: ignore[attr-defined]
    del st


def main() -> int:
    _load_secrets_into_streamlit()
    import auth
    import database as db

    try:
        db.init_db()
    except db.DatabaseError as exc:
        print(f"Database error: {exc}")
        return 1

    print("Create the first BizMind admin account")
    name = input("Full name: ")
    email = input("Email: ")
    password = getpass.getpass("Password (hidden): ")
    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        print("Passwords do not match.")
        return 1
    try:
        auth.create_first_admin(name, email, password)
        # create_first_admin validates the password; _create re-checks confirm == password
    except (auth.AuthError, db.DatabaseError) as exc:
        print(f"Could not create admin: {exc}")
        return 1
    print(f"Admin account created for {auth.normalize_email(email)}. You can now log in as Admin.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
