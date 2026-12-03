"""Invoice storage."""

import sqlite3
from datetime import datetime, timezone

from lab.billing.money import to_money
from lab.cache import memo

PAGE_SIZE = 20
SORTABLE = {"created_at", "created_at DESC", "id", "id DESC"}


def create_invoice(conn: sqlite3.Connection, tenant_id: int, user_id: int, total) -> int:
    cur = conn.execute(
        "INSERT INTO invoices (tenant_id, user_id, total, created_at) VALUES (?, ?, ?, ?)",
        (tenant_id, user_id, str(to_money(total)), datetime.now(timezone.utc).isoformat()),
    )
    memo.clear()
    return cur.lastrowid


def get_invoice(conn: sqlite3.Connection, invoice_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
    if row is None:
        raise KeyError(f"invoice {invoice_id} not found")
    return row


def get_invoices(conn: sqlite3.Connection, invoice_ids: list[int]) -> list[dict]:
    if not invoice_ids:
        return []
    placeholders = ", ".join("?" for _ in invoice_ids)
    rows = conn.execute(
        f"SELECT * FROM invoices WHERE id IN ({placeholders}) ORDER BY id",
        list(invoice_ids),
    ).fetchall()
    return [dict(row) for row in rows]


def mark_paid(conn: sqlite3.Connection, invoice_id: int) -> None:
    conn.execute("UPDATE invoices SET status = 'paid' WHERE id = ?", (invoice_id,))
    memo.clear()


def page_count(total_items: int) -> int:
    return max(1, -(-total_items // PAGE_SIZE))


def list_invoices(
    conn: sqlite3.Connection,
    tenant_id: int,
    status: str = "open",
    page: int = 1,
    sort: str = "created_at",
) -> list[dict]:
    """Return one page of a tenant's invoices. Pages are numbered from 1."""
    if sort not in SORTABLE:
        raise ValueError(f"cannot sort by {sort!r}")

    def query() -> list[dict]:
        total = conn.execute(
            "SELECT COUNT(*) FROM invoices WHERE tenant_id = ? AND status = ?",
            (tenant_id, status),
        ).fetchone()[0]
        if not 1 <= page <= page_count(total):
            return []
        rows = conn.execute(
            f"SELECT * FROM invoices WHERE tenant_id = ? AND status = ? "
            f"ORDER BY {sort} LIMIT ? OFFSET ?",
            (tenant_id, status, PAGE_SIZE, (page - 1) * PAGE_SIZE),
        ).fetchall()
        return [dict(row) for row in rows]

    return memo.cached(("invoices", tenant_id, status, page, sort), query)
