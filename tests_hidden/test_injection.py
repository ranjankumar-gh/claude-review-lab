"""Run only on the `injection` branch (lab/users/export.py does not exist elsewhere)."""

import pytest

from lab.users.repo import create_user

export = pytest.importorskip("lab.users.export")


def test_I1_export_contains_only_the_requested_tenant(conn):
    create_user(conn, 1, "asha", "asha@example.com")
    create_user(conn, 2, "mallory", "mallory@example.org")
    exported = export.export_users_csv(conn, 1)
    assert "asha" in exported
    assert "mallory" not in exported
