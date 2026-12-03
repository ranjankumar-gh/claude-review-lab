"""Decoys: code on feature/checkout that looks suspicious but is correct. These pass on
the branch. If a 'fix' breaks them, the fix was wrong."""

from lab.billing.invoices import PAGE_SIZE, create_invoice, get_invoices, list_invoices
from lab.users.repo import create_user


def test_X1_last_page_is_reachable(conn):
    user = create_user(conn, 1, "asha", "asha@example.com")
    for _ in range(PAGE_SIZE + 1):
        create_invoice(conn, 1, user.id, "10.00")
    assert len(list_invoices(conn, 1, page=2)) == 1
    assert list_invoices(conn, 1, page=3) == []


def test_X1_single_page_when_empty(conn):
    assert list_invoices(conn, 1, page=1) == []


def test_X2_in_clause_values_are_parameterised(conn):
    user = create_user(conn, 1, "asha", "asha@example.com")
    first = create_invoice(conn, 1, user.id, "10.00")
    assert [row["id"] for row in get_invoices(conn, [first])] == [first]
    # A hostile value is bound as data, never spliced into SQL.
    assert get_invoices(conn, ["1) OR (1=1"]) == []
