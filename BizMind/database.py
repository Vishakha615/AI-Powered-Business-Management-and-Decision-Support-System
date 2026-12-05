"""MySQL access layer for BizMind (SQLAlchemy + PyMySQL).

Credentials are never stored in source code. They are read, in this order, from:
  1. environment variables  BIZMIND_DB_HOST / _PORT / _USER / _PASSWORD / _NAME / _SSL
  2. Streamlit secrets      [mysql] section of .streamlit/secrets.toml
                            (or the "Secrets" box on Streamlit Community Cloud)

Every query is parameterised (SQLAlchemy ``text`` with bound parameters).
"""

from __future__ import annotations

import os
import re
import ssl
import threading
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, Engine
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

ROLES = ("admin", "manager", "employee", "supplier")
STATUSES = ("active", "inactive")


class DatabaseError(Exception):
    """Raised with a user-friendly message when the database is unavailable or misconfigured."""


class DuplicateEmailError(Exception):
    """Raised when an email address is already registered."""


# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
def _load_config() -> dict[str, Any]:
    cfg: dict[str, Any] = {}
    try:
        import streamlit as st

        if "mysql" in st.secrets:
            cfg.update(dict(st.secrets["mysql"]))
    except Exception:  # no secrets file / not running under Streamlit
        pass

    env_map = {
        "host": "BIZMIND_DB_HOST",
        "port": "BIZMIND_DB_PORT",
        "user": "BIZMIND_DB_USER",
        "password": "BIZMIND_DB_PASSWORD",
        "database": "BIZMIND_DB_NAME",
        "ssl": "BIZMIND_DB_SSL",
    }
    for key, env in env_map.items():
        if os.environ.get(env):
            cfg[key] = os.environ[env]

    missing = [k for k in ("host", "user", "password", "database") if not cfg.get(k)]
    if missing:
        raise DatabaseError(
            "Database settings are missing: " + ", ".join(missing) + ". "
            "Create .streamlit/secrets.toml from .streamlit/secrets.toml.example "
            "(or add the [mysql] secrets in Streamlit Community Cloud)."
        )
    if not re.fullmatch(r"[A-Za-z0-9_]{1,64}", str(cfg["database"])):
        raise DatabaseError("The database name may only contain letters, digits and underscores.")
    try:
        cfg["port"] = int(cfg.get("port", 3306))
    except (TypeError, ValueError):
        raise DatabaseError("The database port must be a number.") from None
    return cfg


def _truthy(value: Any) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _connect_args(cfg: dict[str, Any]) -> dict[str, Any]:
    args: dict[str, Any] = {"connect_timeout": 10}
    if cfg.get("ssl_ca"):
        args["ssl"] = {"ca": str(cfg["ssl_ca"])}
    elif _truthy(cfg.get("ssl", False)):
        try:
            import certifi

            context = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            context = ssl.create_default_context()
        args["ssl"] = context
    return args


def _url(cfg: dict[str, Any], with_database: bool) -> URL:
    return URL.create(
        "mysql+pymysql",
        username=str(cfg["user"]),
        password=str(cfg["password"]),
        host=str(cfg["host"]),
        port=cfg["port"],
        database=str(cfg["database"]) if with_database else None,
        query={"charset": "utf8mb4"},
    )


# --------------------------------------------------------------------------- #
# Engine + schema bootstrap
# --------------------------------------------------------------------------- #
_engine: Engine | None = None
_ready = False
_lock = threading.Lock()

_CREATE_USERS = """
CREATE TABLE IF NOT EXISTS users (
    user_id       INT UNSIGNED NOT NULL AUTO_INCREMENT,
    full_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role          ENUM('admin','manager','employee','supplier') NOT NULL,
    status        ENUM('active','inactive') NOT NULL DEFAULT 'active',
    created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
"""


def _friendly(exc: Exception) -> DatabaseError:
    msg = str(exc).lower()
    if "access denied" in msg:
        hint = "The database username or password is incorrect."
    elif "can't connect" in msg or "connection refused" in msg or "timed out" in msg:
        hint = "Could not reach the MySQL server. Check that it is running and that host/port are correct."
    elif "unknown database" in msg:
        hint = "The database does not exist and could not be created automatically."
    else:
        hint = "A database error occurred."
    return DatabaseError(hint)


def get_engine() -> Engine:
    global _engine
    with _lock:
        if _engine is None:
            cfg = _load_config()
            # Create the database itself when the account is allowed to (typical locally).
            try:
                bootstrap = create_engine(_url(cfg, False), connect_args=_connect_args(cfg))
                with bootstrap.begin() as conn:
                    conn.execute(
                        text(f"CREATE DATABASE IF NOT EXISTS `{cfg['database']}` "
                             "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
                    )
                bootstrap.dispose()
            except SQLAlchemyError:
                pass  # hosted providers: database already exists, CREATE is not permitted
            _engine = create_engine(
                _url(cfg, True),
                connect_args=_connect_args(cfg),
                pool_pre_ping=True,
                pool_recycle=280,
                pool_size=5,
                max_overflow=5,
            )
        return _engine


def init_db() -> None:
    """Connect and create the tables if they do not exist. Raises DatabaseError on failure."""
    global _ready, _engine
    if _ready:
        return
    try:
        with get_engine().begin() as conn:
            conn.execute(text(_CREATE_USERS))
        _ready = True
    except DatabaseError:
        raise
    except SQLAlchemyError as exc:
        if _engine is not None:
            _engine.dispose()
        _engine = None
        raise _friendly(exc) from exc


def _run(fn):
    """Run a DB operation, translating driver errors into DatabaseError."""
    init_db()
    try:
        with get_engine().begin() as conn:
            return fn(conn)
    except (DuplicateEmailError, DatabaseError):
        raise
    except SQLAlchemyError as exc:
        raise _friendly(exc) from exc


# --------------------------------------------------------------------------- #
# User queries (all parameterised)
# --------------------------------------------------------------------------- #
_COLS = "user_id, full_name, email, password_hash, role, status, created_at"


def _row(r) -> dict[str, Any] | None:
    return dict(r._mapping) if r is not None else None


def get_user_by_email(email: str) -> dict[str, Any] | None:
    return _run(lambda c: _row(c.execute(
        text(f"SELECT {_COLS} FROM users WHERE email = :email"), {"email": email}).first()))


def get_user_by_id(user_id: int) -> dict[str, Any] | None:
    return _run(lambda c: _row(c.execute(
        text(f"SELECT {_COLS} FROM users WHERE user_id = :id"), {"id": user_id}).first()))


def list_users() -> list[dict[str, Any]]:
    return _run(lambda c: [dict(r._mapping) for r in c.execute(
        text(f"SELECT {_COLS} FROM users ORDER BY user_id"))])


def count_users_by_role() -> dict[str, int]:
    rows = _run(lambda c: c.execute(text("SELECT role, COUNT(*) AS n FROM users GROUP BY role")).all())
    counts = {r: 0 for r in ROLES}
    counts.update({row[0]: int(row[1]) for row in rows})
    return counts


def count_active_admins(exclude_user_id: int | None = None) -> int:
    return int(_run(lambda c: c.execute(
        text("SELECT COUNT(*) FROM users WHERE role='admin' AND status='active' "
             "AND (:ex IS NULL OR user_id <> :ex)"), {"ex": exclude_user_id}).scalar()))


def insert_user(full_name: str, email: str, password_hash: str, role: str,
                status: str = "active") -> int:
    def op(c):
        try:
            res = c.execute(
                text("INSERT INTO users (full_name, email, password_hash, role, status) "
                     "VALUES (:n, :e, :p, :r, :s)"),
                {"n": full_name, "e": email, "p": password_hash, "r": role, "s": status})
        except IntegrityError as exc:
            raise DuplicateEmailError(email) from exc
        return int(res.lastrowid)
    return _run(op)


def update_user(user_id: int, full_name: str, email: str, role: str) -> None:
    def op(c):
        try:
            c.execute(text("UPDATE users SET full_name=:n, email=:e, role=:r WHERE user_id=:id"),
                      {"n": full_name, "e": email, "r": role, "id": user_id})
        except IntegrityError as exc:
            raise DuplicateEmailError(email) from exc
    _run(op)


def set_status(user_id: int, status: str) -> None:
    _run(lambda c: c.execute(text("UPDATE users SET status=:s WHERE user_id=:id"),
                             {"s": status, "id": user_id}))


def set_password_hash(user_id: int, password_hash: str) -> None:
    _run(lambda c: c.execute(text("UPDATE users SET password_hash=:p WHERE user_id=:id"),
                             {"p": password_hash, "id": user_id}))
