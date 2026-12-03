"""Customer notifications."""

import sqlite3

from lab.users.repo import UserNotFound, get_user


def receipt_message(conn: sqlite3.Connection, user_id: int, invoice_id: int, amount) -> dict:
    user = get_user(conn, user_id)
    if user is None:
        raise UserNotFound(user_id)
    return {
        "to": user.email,
        "subject": f"Receipt for invoice {invoice_id}",
        "body": f"We received your payment of {amount}.",
    }
