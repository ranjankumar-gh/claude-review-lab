"""Checkout: apply discounts and charge the customer's card."""

import sqlite3
from decimal import Decimal

from lab.billing.gateway import FakeGateway, GatewayTimeout
from lab.billing.invoices import get_invoice, mark_paid
from lab.billing.money import to_cents, to_money

MAX_ATTEMPTS = 3


def apply_discount(total: Decimal, percent: int) -> Decimal:
    return to_money(total * (100 - percent) / 100)


def checkout(
    conn: sqlite3.Connection,
    gateway: FakeGateway,
    invoice_id: int,
    discount_percent: int = 0,
) -> str:
    invoice = get_invoice(conn, invoice_id)
    amount = apply_discount(Decimal(invoice["total"]), discount_percent)

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            charge_id = gateway.charge(to_cents(amount), idempotency_key=f"invoice-{invoice_id}")
            break
        except GatewayTimeout:
            if attempt == MAX_ATTEMPTS:
                raise

    mark_paid(conn, invoice_id)
    return charge_id
