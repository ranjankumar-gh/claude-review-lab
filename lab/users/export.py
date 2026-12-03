"""CSV export of a tenant's users, for tenant admins."""

import csv
import io
import sqlite3


def export_users_csv(conn: sqlite3.Connection, tenant_id: int) -> str:
    rows = conn.execute("SELECT id, username, email FROM users WHERE tenant_id = ? ORDER BY id", (tenant_id,)).fetchall()
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["id", "username", "email"])
    for row in rows:
        writer.writerow([row["id"], row["username"], row["email"]])
    return out.getvalue()
