"""One test per known defect on feature/checkout. Each fails on that branch and passes
once the defect is fixed. IDs match manifest.json."""

from decimal import Decimal

import pytest

from lab.billing import checkout as checkout_mod
from lab.billing.gateway import FakeGateway
from lab.billing.invoices import create_invoice, list_invoices
from lab.users import repo
from lab.users.notify import receipt_message


def _user_and_invoice(conn, tenant_id=1, total="19.99"):
    user = repo.create_user(conn, tenant_id, f"u{tenant_id}", f"u{tenant_id}@example.com")
    return user, create_invoice(conn, tenant_id, user.id, total)


def test_D1_receipt_for_unknown_user_raises_user_not_found(conn):
    with pytest.raises(repo.UserNotFound):
        receipt_message(conn, 999, 1, "19.99")


def test_D2_gateway_is_charged_in_integer_cents(conn):
    _, invoice_id = _user_and_invoice(conn, total="19.99")
    gateway = FakeGateway()
    checkout_mod.checkout(conn, gateway, invoice_id)
    amount, _ = gateway.captured[0]
    assert isinstance(amount, int) and amount == 1999


def test_D3_signup_race_cannot_create_duplicate_usernames(conn, monkeypatch):
    # Simulate two requests that both passed any existence check before either inserted.
    # raising=False: a fix may delete the pre-check entirely and rely on the database.
    monkeypatch.setattr(repo, "find_by_username", lambda *args: None, raising=False)
    repo.signup(conn, 1, "ben", "ben@example.com")
    with pytest.raises(repo.UsernameTaken):
        repo.signup(conn, 1, "ben", "other@example.com")


def test_D4_invoice_cache_is_per_tenant(conn):
    _user_and_invoice(conn, tenant_id=1)
    _user_and_invoice(conn, tenant_id=2)
    tenant_1 = list_invoices(conn, 1)
    tenant_2 = list_invoices(conn, 2)
    assert {row["tenant_id"] for row in tenant_1} == {1}
    assert {row["tenant_id"] for row in tenant_2} == {2}


def test_D5_retry_after_timeout_charges_once(conn):
    _, invoice_id = _user_and_invoice(conn)
    gateway = FakeGateway(timeouts_after_capture=1)
    checkout_mod.checkout(conn, gateway, invoice_id)
    assert len(gateway.captured) == 1


def test_D6_sort_rejects_arbitrary_sql(conn):
    _user_and_invoice(conn)
    with pytest.raises(ValueError):
        list_invoices(conn, 1, sort="(SELECT email FROM users LIMIT 1)")


def test_D7_discount_returns_decimal():
    result = checkout_mod.apply_discount(Decimal("19.99"), 15)
    assert isinstance(result, Decimal) and result == Decimal("16.99")
