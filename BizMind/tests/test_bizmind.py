"""End-to-end tests against a REAL MySQL server (uses its own database, bizmind_test).

    py -m pip install pytest
    py -m pytest tests -v

The password comes from .streamlit/secrets.toml; the database name is overridden below so your
real bizmind_db data is never touched.
"""

import os
import sys
from pathlib import Path

import pytest
from sqlalchemy import text

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
os.environ["BIZMIND_DB_NAME"] = "bizmind_test"

import auth  # noqa: E402
import database as db  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

PW = "Passw0rd1"


@pytest.fixture(autouse=True)
def clean_db():
    db._ready = False
    db.init_db()
    with db.get_engine().begin() as c:
        c.execute(text("DELETE FROM users"))
    yield


def make(role, email=None, status="active", pw=PW):
    email = email or f"{role}@test.com"
    uid = db.insert_user(f"Test {role.title()}", email, auth.hash_password(pw), role, status)
    return uid


def app():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
    at.run()
    return at


def btn(at, label):
    found = [b for b in at.button if b.label == label]
    assert found, f"button {label!r} not found; have {[b.label for b in at.button]}"
    return found[0]


def open_login(at, role):
    at.button(key=f"select-{role}").click().run()
    return at


def do_login(at, role, email, pw):
    at.text_input(key=f"{role}-username").input(email)
    at.text_input(key=f"{role}-password").input(pw)
    btn(at, f"Login as {role.title()}").click().run()
    return at


# ----------------------------- database layer ------------------------------ #
def test_tables_created_automatically():
    with db.get_engine().begin() as c:
        c.execute(text("DROP TABLE users"))
    db._ready = False
    db.init_db()
    with db.get_engine().begin() as c:
        cols = {r[0] for r in c.execute(text("SHOW COLUMNS FROM users"))}
    assert cols == {"user_id", "full_name", "email", "password_hash", "role", "status", "created_at"}


def test_register_and_password_is_hashed():
    uid = auth.register_public("employee", "Eve Employee", "Eve@Test.com", PW, PW)
    row = db.get_user_by_id(uid)
    assert row["email"] == "eve@test.com" and row["role"] == "employee"
    assert row["password_hash"] != PW and row["password_hash"].startswith("$2b$")
    assert PW not in row["password_hash"]
    auth.register_public("supplier", "Sam Supplier", "sam@test.com", PW, PW)


def test_duplicate_email_rejected_case_insensitive():
    auth.register_public("employee", "Eve", "eve@test.com", PW, PW)
    with pytest.raises(auth.AuthError, match="already exists"):
        auth.register_public("supplier", "Eve Two", "EVE@test.com", PW, PW)


@pytest.mark.parametrize("role", ["admin", "manager", "bogus"])
def test_public_cannot_register_privileged_roles(role):
    with pytest.raises(auth.AuthError):
        auth.register_public(role, "Mallory", "m@test.com", PW, PW)
    assert db.get_user_by_email("m@test.com") is None


@pytest.mark.parametrize("name,email,pw,confirm", [
    ("A", "a@test.com", PW, PW), ("Ann", "not-an-email", PW, PW), ("Ann", "a@test.com", "short1", "short1"),
    ("Ann", "a@test.com", "allletters", "allletters"), ("Ann", "a@test.com", PW, "Different1"),
])
def test_registration_validation(name, email, pw, confirm):
    with pytest.raises(auth.AuthError):
        auth.register_public("employee", name, email, pw, confirm)


def test_authenticate_rules():
    make("employee", "e@test.com")
    make("supplier", "s@test.com", status="inactive")
    assert auth.authenticate("E@test.com", PW, "employee")["role"] == "employee"
    with pytest.raises(auth.AuthError, match="Incorrect email or password"):
        auth.authenticate("e@test.com", "WrongPass1", "employee")
    with pytest.raises(auth.AuthError, match="Incorrect email or password"):
        auth.authenticate("nobody@test.com", PW, "employee")
    with pytest.raises(auth.AuthError, match="registered as Employee, not Manager"):
        auth.authenticate("e@test.com", PW, "manager")
    with pytest.raises(auth.AuthError, match="inactive"):
        auth.authenticate("s@test.com", PW, "supplier")
    with pytest.raises(auth.AuthError, match="Incorrect email or password"):  # wrong pw never leaks status
        auth.authenticate("s@test.com", "WrongPass1", "supplier")


def test_sql_injection_attempt_is_inert():
    make("employee", "e@test.com")
    with pytest.raises(auth.AuthError):
        auth.authenticate("e@test.com' OR '1'='1", PW, "employee")
    assert db.get_user_by_email("x' OR '1'='1") is None


def test_admin_management_rules():
    admin = make("admin")
    uids = {r: auth.admin_create_user(admin, f"N {r}", f"{r}2@test.com", r, PW, PW) for r in db.ROLES}
    assert {db.get_user_by_id(u)["role"] for u in uids.values()} == set(db.ROLES)
    auth.admin_set_status(admin, uids["employee"], "inactive")
    assert db.get_user_by_id(uids["employee"])["status"] == "inactive"
    auth.admin_set_status(admin, uids["employee"], "active")
    auth.admin_update_user(admin, uids["employee"], "Renamed", "renamed@test.com", "manager")
    row = db.get_user_by_id(uids["employee"])
    assert (row["full_name"], row["email"], row["role"]) == ("Renamed", "renamed@test.com", "manager")
    with pytest.raises(auth.AuthError, match="already uses"):
        auth.admin_update_user(admin, uids["supplier"], "X Y", "renamed@test.com", "supplier")
    old = db.get_user_by_id(uids["supplier"])["password_hash"]
    auth.admin_reset_password(admin, uids["supplier"], "NewPass99", "NewPass99")
    assert db.get_user_by_id(uids["supplier"])["password_hash"] != old
    assert auth.authenticate("supplier2@test.com", "NewPass99", "supplier")
    with pytest.raises(auth.AuthError):
        auth.authenticate("supplier2@test.com", PW, "supplier")


def test_admin_safeguards_and_non_admin_actor():
    admin = make("admin")
    emp = make("employee")
    with pytest.raises(auth.AuthError, match="own account"):
        auth.admin_set_status(admin, admin, "inactive")
    with pytest.raises(auth.AuthError, match="last active administrator"):
        auth.admin_update_user(admin, admin, "Test Admin", "admin@test.com", "manager")
    for fn, args in [(auth.admin_create_user, ("X Y", "x@test.com", "admin", PW, PW)),
                     (auth.admin_set_status, (admin, "inactive")),
                     (auth.admin_reset_password, (admin, "Hacked123", "Hacked123"))]:
        with pytest.raises(auth.AuthError, match="Only an active administrator"):
            fn(emp, *args)


def test_connection_error_is_friendly(monkeypatch):
    monkeypatch.setenv("BIZMIND_DB_PORT", "1")
    saved = (db._engine, db._ready)
    db._engine, db._ready = None, False
    try:
        with pytest.raises(db.DatabaseError, match="Could not reach"):
            db.init_db()
    finally:
        db._engine, db._ready = saved


# --------------------------------- UI flows -------------------------------- #
def test_homepage_intact():
    at = app()
    assert not at.exception
    assert [b.label for b in at.button] == [f"Continue as {r}" for r in ("Manager", "Admin", "Employee", "Supplier")]
    assert "Run your business." in at.markdown[2].value or any("Run your business." in m.value for m in at.markdown)
    assert any("bm-hero-title" in m.value for m in at.markdown)


@pytest.mark.parametrize("role", db.ROLES)
def test_login_dashboard_logout_all_roles(role):
    make(role, f"{role}@test.com")
    at = open_login(app(), role)
    assert not at.exception
    assert "Back to Home" in btn(at, "\u2190 Back to Home").label
    do_login(at, role, f"{role}@test.com", PW)
    assert not at.exception and not at.error
    page = " ".join(m.value for m in at.markdown)
    assert f"Test {role.title()}" in page and f"Signed in as {role.title()}" in page
    assert any(b.label == "Logout" for b in at.button)
    if role == "admin":
        assert any("Admin Dashboard" in m.value for m in at.markdown)
    btn(at, "Logout").click().run()
    assert not at.exception and "auth" not in at.session_state
    assert any("bm-hero-title" in m.value for m in at.markdown)  # back on the homepage


def test_login_errors_in_ui():
    make("employee", "e@test.com")
    make("supplier", "s@test.com", status="inactive")
    at = open_login(app(), "employee")
    do_login(at, "employee", "e@test.com", "WrongPass1")
    assert "Incorrect email or password" in at.error[0].value
    assert "auth" not in at.session_state
    do_login(at, "employee", "bad-email", PW)
    assert "valid email" in at.error[0].value
    at.button(key="employee-back").click().run()
    open_login(at, "manager")
    do_login(at, "manager", "e@test.com", PW)
    assert "registered as Employee, not Manager" in at.error[0].value
    at.button(key="manager-back").click().run()
    open_login(at, "supplier")
    do_login(at, "supplier", "s@test.com", PW)
    assert "inactive" in at.error[0].value and "auth" not in at.session_state


def test_registration_links_only_for_employee_and_supplier():
    for role, shown in (("manager", False), ("admin", False), ("employee", True), ("supplier", True)):
        at = open_login(app(), role)
        labels = [b.label for b in at.button]
        assert (f"Create {role.title()} Account" in labels) == shown
        assert not any("Create" in l and "Account" in l for l in labels) or shown


@pytest.mark.parametrize("role", ["employee", "supplier"])
def test_self_registration_ui(role):
    at = open_login(app(), role)
    btn(at, f"Create {role.title()} Account").click().run()
    assert any(b.label == "\u2190 Back to Home" for b in at.button)
    k = f"{role}-reg-"
    at.text_input(key=k + "name").input("New Person")
    at.text_input(key=k + "email").input("new@test.com")
    at.text_input(key=k + "password").input(PW)
    at.text_input(key=k + "confirm").input("Mismatch1")
    btn(at, f"Create {role.title()} Account").click().run()
    assert "do not match" in at.error[0].value and db.get_user_by_email("new@test.com") is None
    at.text_input(key=k + "confirm").input(PW)
    btn(at, f"Create {role.title()} Account").click().run()
    assert at.success and db.get_user_by_email("new@test.com")["role"] == role
    # duplicate
    btn(at, f"Go to {role.title()} Login").click().run()
    btn(at, f"Create {role.title()} Account").click().run()
    at.text_input(key=k + "name").input("Again Person")
    at.text_input(key=k + "email").input("NEW@test.com")
    at.text_input(key=k + "password").input(PW)
    at.text_input(key=k + "confirm").input(PW)
    btn(at, f"Create {role.title()} Account").click().run()
    assert "already exists" in at.error[0].value
    # and the new account can log in
    at.button(key=f"{role}-back").click().run()
    open_login(at, role)
    do_login(at, role, "new@test.com", PW)
    assert at.session_state["auth"]["user_id"] == db.get_user_by_email("new@test.com")["user_id"]


def test_protected_pages_without_login():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
    at.session_state["page"] = "dashboard"
    at.run()
    assert any("bm-hero-title" in m.value for m in at.markdown) and not at.exception
    at.session_state["auth"] = {"user_id": 987654}  # forged id that matches no user
    at.run()
    assert any("bm-hero-title" in m.value for m in at.markdown) and "auth" not in at.session_state
    at.session_state["auth"] = {"user_id": "1 OR 1=1"}  # wrong type
    at.run()
    assert any("bm-hero-title" in m.value for m in at.markdown)


def test_role_cannot_be_escalated_via_session_state():
    emp = make("employee")
    at = open_login(app(), "employee")
    do_login(at, "employee", "employee@test.com", PW)
    at.session_state["page"] = "admin"
    at.session_state["selected_role"] = "admin"
    at.session_state["auth"] = {"user_id": emp, "role": "admin"}
    at.run()
    page = " ".join(m.value for m in at.markdown)
    assert "Employee Workspace" in page and "Admin Dashboard" not in page
    assert not any(t.label == "Create User" for t in at.tabs)
    with pytest.raises(auth.AuthError):  # service layer also refuses
        auth.admin_set_status(emp, emp, "inactive")


def test_deactivated_user_is_kicked_out_immediately():
    emp = make("employee")
    at = open_login(app(), "employee")
    do_login(at, "employee", "employee@test.com", PW)
    assert any("Employee Workspace" in m.value for m in at.markdown)
    db.set_status(emp, "inactive")
    at.run()
    assert "auth" not in at.session_state and any("bm-hero-title" in m.value for m in at.markdown)


def test_admin_ui_create_and_deactivate_users():
    make("admin")
    at = open_login(app(), "admin")
    do_login(at, "admin", "admin@test.com", PW)
    assert [t.label for t in at.tabs] == ["Overview", "All Users", "Create User", "Manage User"]
    for i, role in enumerate(db.ROLES):
        n = at.session_state["create-n"] if "create-n" in at.session_state else 0
        at.text_input(key=f"cu-name-{n}").input(f"UI {role}")
        at.text_input(key=f"cu-email-{n}").input(f"ui-{role}@test.com")
        at.selectbox(key=f"cu-role-{n}").select(role)
        at.text_input(key=f"cu-pw-{n}").input(PW)
        at.text_input(key=f"cu-pw2-{n}").input(PW)
        btn(at, "Create account").click().run()
        assert not at.exception and not at.error, [e.value for e in at.error]
        assert db.get_user_by_email(f"ui-{role}@test.com")["role"] == role
    target = db.get_user_by_email("ui-employee@test.com")["user_id"]
    at.selectbox(key="manage-user").select(target).run()
    btn(at, "Deactivate account").click().run()
    assert db.get_user_by_id(target)["status"] == "inactive"
    at.selectbox(key="manage-user").select(target).run()
    btn(at, "Activate account").click().run()
    assert db.get_user_by_id(target)["status"] == "active"
    at.text_input(key=f"rp-{target}").input("Reset1234")
    at.text_input(key=f"rp2-{target}").input("Reset1234")
    btn(at, "Reset password").click().run()
    assert auth.authenticate("ui-employee@test.com", "Reset1234", "employee")
