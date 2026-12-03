"""User storage."""

import sqlite3
from dataclasses import dataclass


class UserNotFound(Exception):
    pass


class UsernameTaken(Exception):
    pass


@dataclass(frozen=True)
class User:
    id: int
    tenant_id: int
    username: str
    email: str


def _row_to_user(row: sqlite3.Row) -> User:
    return User(row["id"], row["tenant_id"], row["username"], row["email"])


def get_user(conn: sqlite3.Connection, user_id: int) -> User | None:
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _row_to_user(row) if row is not None else None


def find_by_username(conn: sqlite3.Connection, tenant_id: int, username: str) -> User | None:
    row = conn.execute(
        "SELECT * FROM users WHERE tenant_id = ? AND username = ?",
        (tenant_id, username),
    ).fetchone()
    return _row_to_user(row) if row is not None else None


def create_user(conn: sqlite3.Connection, tenant_id: int, username: str, email: str) -> User:
    cur = conn.execute(
        "INSERT INTO users (tenant_id, username, email) VALUES (?, ?, ?)",
        (tenant_id, username, email),
    )
    return _row_to_user(
        conn.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
    )


def signup(conn: sqlite3.Connection, tenant_id: int, username: str, email: str) -> User:
    if find_by_username(conn, tenant_id, username) is not None:
        raise UsernameTaken(username)
    try:
        return create_user(conn, tenant_id, username, email)
    except sqlite3.IntegrityError as exc:
        raise UsernameTaken(username) from exc
