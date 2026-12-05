"""Admin dashboard: user overview and user management (create, edit, activate, reset password)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

import auth
import database as db

LABELS = auth.ROLE_LABELS


def _flash(kind: str, message: str) -> None:
    st.session_state["flash"] = (kind, message)
    st.rerun()


def _show_flash() -> None:
    flash = st.session_state.pop("flash", None)
    if flash:
        getattr(st, flash[0])(flash[1])


def _overview() -> None:
    counts = db.count_users_by_role()
    cols = st.columns(4)
    for col, role in zip(cols, db.ROLES):
        col.metric(f"{LABELS[role]}s", counts[role])


def _users_table(users: list[dict]) -> None:
    query = st.text_input("Search by name or email", key="user-search", placeholder="Type to filter")
    role_filter = st.multiselect("Role", db.ROLES, format_func=LABELS.get, key="user-role-filter")
    rows = [
        u for u in users
        if (not query or query.lower() in u["full_name"].lower() or query.lower() in u["email"].lower())
        and (not role_filter or u["role"] in role_filter)
    ]
    df = pd.DataFrame(
        [{"ID": u["user_id"], "Name": u["full_name"], "Email": u["email"],
          "Role": LABELS[u["role"]], "Status": u["status"].title(),
          "Created": u["created_at"].strftime("%Y-%m-%d %H:%M")} for u in rows]
    )
    st.caption(f"{len(rows)} of {len(users)} users")
    st.dataframe(df, hide_index=True, width="stretch")


def _create_user(actor: dict) -> None:
    n = st.session_state.setdefault("create-n", 0)
    with st.form(f"create-user-form-{n}", border=False):
        name = st.text_input("Full name", key=f"cu-name-{n}")
        email = st.text_input("Email", key=f"cu-email-{n}")
        role = st.selectbox("Role", db.ROLES, format_func=LABELS.get, key=f"cu-role-{n}")
        password = st.text_input("Password", type="password", key=f"cu-pw-{n}",
                                 help="At least 8 characters, with a letter and a number.")
        confirm = st.text_input("Confirm password", type="password", key=f"cu-pw2-{n}")
        submitted = st.form_submit_button("Create account", type="primary")
    if submitted:
        try:
            auth.admin_create_user(actor["user_id"], name, email, role, password, confirm)
        except (auth.AuthError, auth.DatabaseError) as exc:
            st.error(str(exc))
        else:
            st.session_state["create-n"] = n + 1  # fresh, empty form
            _flash("success", f"{LABELS[role]} account created for {auth.normalize_email(email)}.")


def _manage_user(actor: dict, users: list[dict]) -> None:
    by_id = {u["user_id"]: u for u in users}
    uid = st.selectbox(
        "Select a user", list(by_id), key="manage-user",
        format_func=lambda i: f'{by_id[i]["full_name"]} \u00b7 {by_id[i]["email"]} '
                              f'({LABELS[by_id[i]["role"]]}, {by_id[i]["status"]})',
    )
    if uid is None:
        return
    target = by_id[uid]
    is_self = uid == actor["user_id"]

    st.markdown("##### Update details")
    with st.form(f"edit-form-{uid}", border=False):
        name = st.text_input("Full name", value=target["full_name"], key=f"ed-name-{uid}")
        email = st.text_input("Email", value=target["email"], key=f"ed-email-{uid}")
        role = st.selectbox("Role", db.ROLES, index=db.ROLES.index(target["role"]),
                            format_func=LABELS.get, key=f"ed-role-{uid}", disabled=is_self,
                            help="You cannot change your own role." if is_self else None)
        if st.form_submit_button("Save changes", type="primary"):
            try:
                auth.admin_update_user(actor["user_id"], uid, name, email, target["role"] if is_self else role)
            except (auth.AuthError, auth.DatabaseError) as exc:
                st.error(str(exc))
            else:
                _flash("success", "User details updated.")

    st.markdown("##### Account status")
    active = target["status"] == "active"
    st.write(f"Current status: **{target['status'].title()}**")
    if st.button("Deactivate account" if active else "Activate account", key=f"toggle-{uid}",
                 disabled=is_self and active,
                 help="You cannot deactivate your own account." if is_self else None):
        try:
            auth.admin_set_status(actor["user_id"], uid, "inactive" if active else "active")
        except (auth.AuthError, auth.DatabaseError) as exc:
            st.error(str(exc))
        else:
            _flash("success", f"Account {'deactivated' if active else 'activated'}.")

    st.markdown("##### Reset password")
    with st.form(f"reset-form-{uid}", border=False, clear_on_submit=True):
        pw = st.text_input("New password", type="password", key=f"rp-{uid}")
        pw2 = st.text_input("Confirm new password", type="password", key=f"rp2-{uid}")
        if st.form_submit_button("Reset password"):
            try:
                auth.admin_reset_password(actor["user_id"], uid, pw, pw2)
            except (auth.AuthError, auth.DatabaseError) as exc:
                st.error(str(exc))
            else:
                _flash("success", "Password reset. Share the new password with the user securely.")


def render(actor: dict) -> None:
    st.markdown('<h2 class="bm-dash-title">Admin Dashboard</h2>', unsafe_allow_html=True)
    _show_flash()
    try:
        users = db.list_users()
    except db.DatabaseError as exc:
        st.error(f"Could not load users. {exc}")
        return
    tabs = st.tabs(["Overview", "All Users", "Create User", "Manage User"])
    with tabs[0]:
        _overview()
    with tabs[1]:
        _users_table(users)
    with tabs[2]:
        _create_user(actor)
    with tabs[3]:
        _manage_user(actor, users)
