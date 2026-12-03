"""Invoice storage."""

import sqlite3
from datetime import datetime, timezone

from lab.billing.money import to_money


def create_invoice(conn: sqlite3.Connection, tenant_id: int, user_id: int, total) -> int:
    cur = conn.execute(
        "INSERT INTO invoices (tenant_id, user_id, total, created_at) VALUES (?, ?, ?, ?)",
        (tenant_id, user_id, str(to_money(total)), datetime.now(timezone.utc).isoformat()),
    )
    return cur.lastrowid


def get_invoice(conn: sqlite3.Connection, invoice_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
    if row is None:
        raise KeyError(f"invoice {invoice_id} not found")
    return row
