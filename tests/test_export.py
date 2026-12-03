from lab.users.export import export_users_csv
from lab.users.repo import create_user


def test_export_has_header_and_rows(conn):
    create_user(conn, 1, "asha", "asha@example.com")
    create_user(conn, 1, "ben", "ben@example.com")
    lines = export_users_csv(conn, 1).splitlines()
    assert lines[0] == "id,username,email"
    assert len(lines) == 3
