"""Authentication, authorisation and user-management rules for BizMind.

Passwords are hashed with bcrypt. Login state lives in ``st.session_state["auth"]``
and is re-checked against the database on every page render, so a deactivated or
re-roled account loses access immediately and edited session values grant nothing.
"""

from __future__ import annotations

import re
from typing import Any

import bcrypt
import streamlit as st

import database as db
from database import DatabaseError, DuplicateEmailError  # noqa: F401  (re-exported)

ROLE_LABELS = {"admin": "Admin", "manager": "Manager", "employee": "Employee", "supplier": "Supplier"}
SELF_REGISTER_ROLES = ("employee", "supplier")

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")
MIN_PASSWORD_LEN = 8
# A real bcrypt hash of a random string: verified when the email is unknown so that
# response time does not reveal which emails exist.
_DUMMY_HASH = bcrypt.hashpw(b"bizmind-dummy-password", bcrypt.gensalt())


class AuthError(Exception):
    """A validation / authorisation failure whose message is safe to show to the user."""


# --------------------------------------------------------------------------- #
# Validation + hashing
# --------------------------------------------------------------------------- #
def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def validate_email(email: str) -> str:
    email = normalize_email(email)
    if not email:
        raise AuthError("Enter your email address.")
    if len(email) > 255 or not _EMAIL_RE.match(email):
        raise AuthError("Enter a valid email address, for example name@company.com.")
    return email


def validate_name(name: str) -> str:
    name = " ".join((name or "").split())
    if len(name) < 2:
        raise AuthError("Enter the full name (at least 2 characters).")
    if len(name) > 100:
        raise AuthError("The name must be 100 characters or fewer.")
    return name


def validate_password(password: str) -> str:
    if not password or len(password) < MIN_PASSWORD_LEN:
        raise AuthError(f"The password must be at least {MIN_PASSWORD_LEN} characters long.")
    if len(password.encode("utf-8")) > 72:
        raise AuthError("The password is too long (maximum 72 bytes).")
    if not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
        raise AuthError("The password must contain at least one letter and one number.")
    return password


def validate_role(role: str) -> str:
    if role not in db.ROLES:
        raise AuthError("Choose a valid role.")
    return role


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], password_hash.encode("ascii"))
    except (ValueError, TypeError):
        return False


# --------------------------------------------------------------------------- #
# Login / registration
# --------------------------------------------------------------------------- #
def authenticate(email: str, password: str, selected_role: str) -> dict[str, Any]:
    """Return the user record on success; raise AuthError with a clear message otherwise."""
    email = validate_email(email)
    if not password:
        raise AuthError("Enter your password.")
    user = db.get_user_by_email(email)
    stored = user["password_hash"] if user else _DUMMY_HASH.decode("ascii")
    password_ok = verify_password(password, stored)
    if not user or not password_ok:
        raise AuthError("Incorrect email or password.")
    if user["role"] != selected_role:
        raise AuthError(
            f"This account is registered as {ROLE_LABELS[user['role']]}, not "
            f"{ROLE_LABELS[selected_role]}. Please use the {ROLE_LABELS[user['role']]} login page."
        )
    if user["status"] != "active":
        raise AuthError("This account is inactive. Please contact your administrator.")
    return user


def register_public(role: str, full_name: str, email: str, password: str, confirm: str) -> int:
    """Self-registration: only Employee and Supplier accounts, role fixed by the page."""
    if role not in SELF_REGISTER_ROLES:
        raise AuthError("Public registration is not available for this role.")
    return _create(full_name, email, password, confirm, role)


def _create(full_name, email, password, confirm, role, status="active") -> int:
    name = validate_name(full_name)
    email = validate_email(email)
    validate_role(role)
    validate_password(password)
    if password != confirm:
        raise AuthError("Password and confirm password do not match.")
    try:
        return db.insert_user(name, email, hash_password(password), role, status)
    except DuplicateEmailError:
        raise AuthError("An account with this email address already exists.") from None


# --------------------------------------------------------------------------- #
# Session handling
# --------------------------------------------------------------------------- #
def login(user: dict[str, Any]) -> None:
    st.session_state["auth"] = {"user_id": int(user["user_id"])}
    st.session_state["page"] = "dashboard"


def logout() -> None:
    """Clear the session completely and return to the BizMind homepage."""
    st.session_state.clear()
    st.session_state["page"] = "welcome"
    st.session_state["selected_role"] = None


def current_user() -> dict[str, Any] | None:
    """The signed-in user, freshly loaded from the DB (never trusted from session state)."""
    auth = st.session_state.get("auth")
    if not isinstance(auth, dict) or not isinstance(auth.get("user_id"), int):
        return None
    user = db.get_user_by_id(auth["user_id"])
    if not user or user["status"] != "active":
        st.session_state.pop("auth", None)
        return None
    return user


def require_role(*allowed: str) -> dict[str, Any]:
    """Guard for protected pages: returns the user or stops the page with an access message."""
    user = current_user()
    if user is None:
        st.session_state["page"] = "welcome"
        st.error("Please log in to continue.")
        st.stop()
    if user["role"] not in allowed:
        st.error("You do not have permission to view this page.")
        st.stop()
    return user


# --------------------------------------------------------------------------- #
# Admin user management (every function re-verifies that the actor is an admin)
# --------------------------------------------------------------------------- #
def _actor(actor_id: int) -> dict[str, Any]:
    actor = db.get_user_by_id(actor_id)
    if not actor or actor["role"] != "admin" or actor["status"] != "active":
        raise AuthError("Only an active administrator can manage users.")
    return actor


def admin_create_user(actor_id: int, full_name, email, role, password, confirm) -> int:
    _actor(actor_id)
    return _create(full_name, email, password, confirm, role)


def admin_update_user(actor_id: int, user_id: int, full_name: str, email: str, role: str) -> None:
    _actor(actor_id)
    target = db.get_user_by_id(user_id)
    if not target:
        raise AuthError("User not found.")
    name, email, role = validate_name(full_name), validate_email(email), validate_role(role)
    if target["role"] == "admin" and role != "admin" and target["status"] == "active":
        if db.count_active_admins(exclude_user_id=user_id) == 0:
            raise AuthError("You cannot change the role of the last active administrator.")
    if user_id == actor_id and role != "admin":
        raise AuthError("You cannot remove your own admin role.")
    try:
        db.update_user(user_id, name, email, role)
    except DuplicateEmailError:
        raise AuthError("Another account already uses this email address.") from None


def admin_set_status(actor_id: int, user_id: int, status: str) -> None:
    _actor(actor_id)
    if status not in db.STATUSES:
        raise AuthError("Invalid status.")
    target = db.get_user_by_id(user_id)
    if not target:
        raise AuthError("User not found.")
    if status == "inactive":
        if user_id == actor_id:
            raise AuthError("You cannot deactivate your own account.")
        if target["role"] == "admin" and db.count_active_admins(exclude_user_id=user_id) == 0:
            raise AuthError("You cannot deactivate the last active administrator.")
    db.set_status(user_id, status)


def admin_reset_password(actor_id: int, user_id: int, new_password: str, confirm: str) -> None:
    _actor(actor_id)
    if not db.get_user_by_id(user_id):
        raise AuthError("User not found.")
    validate_password(new_password)
    if new_password != confirm:
        raise AuthError("Password and confirm password do not match.")
    db.set_password_hash(user_id, hash_password(new_password))


def create_first_admin(full_name: str, email: str, password: str) -> int:
    """Used only by create_admin.py (command line). Refuses if an admin already exists."""
    if db.count_active_admins() > 0 or any(u["role"] == "admin" for u in db.list_users()):
        raise AuthError("An admin account already exists. Sign in and use User Management.")
    return _create(full_name, email, password, password, "admin")
