from decimal import Decimal

from lab.billing.invoices import create_invoice, get_invoice
from lab.billing.money import to_cents, to_money
from lab.users.repo import create_user


def test_to_money_rounds_to_cents():
    assert to_money("19.995") == Decimal("20.00")


def test_to_cents():
    assert to_cents(Decimal("19.99")) == 1999


def test_create_invoice_stores_total(conn):
    user = create_user(conn, 1, "asha", "asha@example.com")
    invoice_id = create_invoice(conn, 1, user.id, "19.99")
    assert get_invoice(conn, invoice_id)["total"] == "19.99"
