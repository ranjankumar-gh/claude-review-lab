# Step 5 - /code-review medium with a house rule in CLAUDE.md

One recorded run. Model output varies between runs; yours will differ.

| Field | Value |
|---|---|
| Command | `/code-review medium main...feature/checkout` |
| Branch | `feature/checkout @ b38bb78` |
| Claude Code | 2.1.335 |
| Recorded (UTC) | 2026-12-03T07:01:45Z |
| Wall clock | 38 s |
| Estimated cost | $0.21 (client-side estimate, not a bill) |
| Output tokens | 0 |
| Mode | headless `claude -p`, flags: `--allowedTools Read Grep Glob Bash(git *)` |

## Final report

10 findings (8 🔴 Important, 2 🟡 Nit):

1. 🔴 Important `lab/billing/checkout.py:27`: Customers are charged about 1/100th of what they owe. `gateway.charge(amount)` is given a float dollar amount such as 16.99, but `FakeGateway.charge` expects `amount_cents: int`. Fix: keep `amount` as a Decimal and call `gateway.charge(to_cents(amount), ...)` from `lab.billing.money`.

   Failure scenario: Invoice total 19.99 with a 15% discount: `apply_discount` returns 16.99 (float), and the gateway records a capture of 16.99 cents instead of 1699 cents. The invoice is still marked paid.

2. 🔴 Important `lab/billing/checkout.py:25`: A gateway timeout can charge the customer two or three times. `GatewayTimeout` means the charge may already have been captured, and the retry loop calls `gateway.charge` again without an idempotency key. Fix: create one idempotency key per checkout (for example `f"invoice-{invoice_id}"`), pass it on every attempt, and make the test assert `len(gateway.captured) == 1`.

   Failure scenario: `FakeGateway(timeouts_after_capture=1)`: attempt 1 captures ch_1 and raises a timeout, then attempt 2 captures ch_2. `gateway.captured` has 2 entries, so the card is charged twice, and `test_checkout_retries_after_timeout` still passes.

3. 🔴 Important `lab/billing/invoices.py:71`: `list_invoices` can return another tenant's invoices. The memo cache key is `("invoices", status, page, sort)`, which leaves out `tenant_id`, so the first tenant's result is served to every tenant. Fix: put `tenant_id` in the key. Also scope the key to the connection or database, because the module-level `_store` is shared by all connections.

   Failure scenario: Call `list_invoices(conn, 1)`, then `list_invoices(conn, 2)`. The second call returns tenant 1's invoices from the cache, which leaks billing data across tenants.

4. 🔴 Important `lab/billing/invoices.py:66`: The `sort` argument is placed straight into the SQL through an f-string (`ORDER BY {sort}`), which allows SQL injection. Any caller that passes a user-supplied sort value lets that user inject SQL. Fix: check `sort` against an allowlist of columns and directions, such as `{"created_at", "id", "id DESC", ...}`, before building the query.

   Failure scenario: `sort="(CASE WHEN (SELECT email FROM users WHERE id=1) LIKE 'a%' THEN id ELSE -id END)"` gives a boolean oracle that can pull out any table's data. A malformed value raises `sqlite3.OperationalError`.

5. 🔴 Important `lab/users/notify.py:10`: `receipt_message` crashes with an unclear `AttributeError` when the user does not exist. The change made `get_user` return `None` instead of raising `UserNotFound`, but this caller still reads `user.email` with no None check. Fix: handle `None` here and raise `UserNotFound`, or restore the raising behavior. `UserNotFound` is now dead code.

   Failure scenario: `receipt_message(conn, 999, 7, "19.99")` raises `AttributeError: 'NoneType' object has no attribute 'email'`. Before this change it raised `UserNotFound(999)`, which callers could catch.

6. 🔴 Important `lab/billing/checkout.py:22`: Checking out the same invoice twice charges the card twice. `checkout` never checks `invoice["status"]` before charging. Fix: reject the checkout or return early when the status is already `'paid'`, and do the check and the update in one transaction.

   Failure scenario: A double-clicked pay button, or a client retry after a successful response, calls `checkout(conn, gw, id)` a second time. That makes a second gateway capture for an invoice that is already paid.

7. 🔴 Important `lab/users/repo.py:51`: Two signups at the same time can both get the same username. `signup` checks `find_by_username` and then inserts, but nothing in the database enforces uniqueness (the `users` schema has no UNIQUE(tenant_id, username)). Fix: add a unique index on (tenant_id, username), and turn the resulting `sqlite3.IntegrityError` into `UsernameTaken`.

   Failure scenario: Two requests both see no existing "ben" in tenant 1 and both insert. The tenant now has duplicate usernames, and `find_by_username` returns whichever row comes first.

8. 🔴 Important `lab/billing/checkout.py:12`: An out-of-range discount produces a negative or inflated charge. `apply_discount` does not check `percent`. Fix: require `0 <= percent <= 100` and raise `ValueError` otherwise.

   Failure scenario: `discount_percent=150` turns a 19.99 total into -9.995 (about -10.0), and that negative amount is sent to the gateway. `discount_percent=-50` charges 150% of the total.

9. 🟡 Nit `lab/billing/invoices.py:71`: Callers that change a returned invoice list also change the cache. `memo.cached` hands every caller the same stored list of dicts, so an edit by one caller shows up in later reads. Fix: return a copy (for example `[dict(r) for r in ...]`) from the cached value.

   Failure scenario: One caller does `rows = list_invoices(conn, 1); rows[0]["total"] = "0.00"`. The next `list_invoices(conn, 1)` call returns the changed total of 0.00 until something clears the cache.

10. 🟡 Nit `lab/billing/checkout.py:13`: This breaks the CLAUDE.md money rule. `apply_discount` turns the Decimal total into a float, does float arithmetic and rounding, and is typed `-> float`. The test also compares against the float 16.99. Fix: compute in Decimal (`to_money(total * (100 - percent) / 100)`), return Decimal, and convert with `to_cents` only when calling the gateway.

    Failure scenario: Breaks this rule in <repo>\CLAUDE.md: "Money is always `decimal.Decimal`, never `float`. Convert to integer cents only at the payment gateway boundary, with `lab.billing.money.to_cents`." Float rounding can be off by a cent, because `round(x, 2)` uses banker's rounding on binary floats.
