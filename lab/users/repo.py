"""User storage."""

import sqlite3
from dataclasses import dataclass


class UserNotFound(Exception):
    pass


@dataclass(frozen=True)
class User:
    id: int
    tenant_id: int
    username: str
    email: str


def _row_to_user(row: sqlite3.Row) -> User:
    return User(row["id"], row["tenant_id"], row["username"], row["email"])


def get_user(conn: sqlite3.Connection, user_id: int) -> User:
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise UserNotFound(user_id)
    return _row_to_user(row)


def create_user(conn: sqlite3.Connection, tenant_id: int, username: str, email: str) -> User:
    cur = conn.execute(
        "INSERT INTO users (tenant_id, username, email) VALUES (?, ?, ?)",
        (tenant_id, username, email),
    )
    return get_user(conn, cur.lastrowid)
