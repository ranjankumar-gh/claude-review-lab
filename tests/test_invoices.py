from lab.billing.invoices import PAGE_SIZE, create_invoice, get_invoices, list_invoices
from lab.users.repo import create_user


def _seed(conn, tenant_id, count):
    user = create_user(conn, tenant_id, f"user{tenant_id}", f"u{tenant_id}@example.com")
    return [create_invoice(conn, tenant_id, user.id, "10.00") for _ in range(count)]


def test_first_page_is_full(conn):
    _seed(conn, 1, 25)
    assert len(list_invoices(conn, 1, page=1)) == PAGE_SIZE


def test_last_page_has_remainder(conn):
    _seed(conn, 1, 25)
    assert len(list_invoices(conn, 1, page=2)) == 5


def test_page_past_the_end_is_empty(conn):
    _seed(conn, 1, 25)
    assert list_invoices(conn, 1, page=3) == []


def test_sort_newest_first(conn):
    user = create_user(conn, 1, "asha", "asha@example.com")
    create_invoice(conn, 1, user.id, "30.00")
    create_invoice(conn, 1, user.id, "5.00")
    totals = [row["total"] for row in list_invoices(conn, 1, sort="id DESC")]
    assert totals == ["5.00", "30.00"]


def test_get_invoices_by_ids(conn):
    ids = _seed(conn, 1, 3)
    assert [row["id"] for row in get_invoices(conn, [ids[2], ids[0]])] == [ids[0], ids[2]]
