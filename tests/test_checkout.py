from decimal import Decimal

from lab.billing.checkout import apply_discount, checkout
from lab.billing.gateway import FakeGateway
from lab.billing.invoices import create_invoice, get_invoice
from lab.users.repo import create_user


def _invoice(conn, total="19.99"):
    user = create_user(conn, 1, "asha", "asha@example.com")
    return create_invoice(conn, 1, user.id, total)


def test_apply_discount():
    assert apply_discount(Decimal("19.99"), 15) == Decimal("16.99")


def test_checkout_marks_invoice_paid(conn):
    invoice_id = _invoice(conn)
    charge_id = checkout(conn, FakeGateway(), invoice_id)
    assert charge_id.startswith("ch_")
    assert get_invoice(conn, invoice_id)["status"] == "paid"


def test_checkout_retries_after_timeout(conn):
    invoice_id = _invoice(conn)
    checkout(conn, FakeGateway(timeouts_after_capture=1), invoice_id)
    assert get_invoice(conn, invoice_id)["status"] == "paid"
