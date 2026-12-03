"""Checkout: apply discounts and charge the customer's card."""

import sqlite3
from decimal import Decimal

from lab.billing.gateway import FakeGateway, GatewayTimeout
from lab.billing.invoices import get_invoice, mark_paid

MAX_ATTEMPTS = 3


def apply_discount(total: Decimal, percent: int) -> float:
    return round(float(total) * (100 - percent) / 100, 2)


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
            charge_id = gateway.charge(amount)
            break
        except GatewayTimeout:
            if attempt == MAX_ATTEMPTS:
                raise

    mark_paid(conn, invoice_id)
    return charge_id
