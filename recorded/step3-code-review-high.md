# Step 3 - /code-review high

One recorded run. Model output varies between runs; yours will differ.

| Field | Value |
|---|---|
| Command | `/code-review high main...feature/checkout` |
| Branch | `feature/checkout @ 2e8cc24` |
| Claude Code | 2.1.335 |
| Recorded (UTC) | 2026-12-03T06:56:32Z |
| Wall clock | 36 s |
| Estimated cost | $0.20 (client-side estimate, not a bill) |
| Output tokens | 0 |
| Mode | headless `claude -p`, flags: `--allowedTools Read Grep Glob Bash(git *)` |

## Final report

10 findings (10 🔴 Important):

1. 🔴 Important `lab/billing/invoices.py:71`: One tenant can get another tenant's invoices. The `list_invoices` cache key is `("invoices", status, page, sort)`, which leaves out `tenant_id`, and the global memo store is shared by every connection. Whichever tenant runs the query first fills the cache, and every later tenant with the same status, page and sort gets that tenant's rows. Fix: put `tenant_id` in the cache key, and scope the cache per database or connection.

   Failure scenario: Tenant 1 calls list_invoices(conn, 1) and the result is cached. Tenant 2 then calls list_invoices(conn, 2) and gets tenant 1's invoices from the cache, so data leaks across tenants.

2. 🔴 Important `lab/billing/invoices.py:66`: The `sort` value is pasted straight into the SQL text with `ORDER BY {sort}`, so it can be used for SQL injection. If `sort` comes from a request parameter, a caller can inject any SQL expression or subquery. Fix: check `sort` against an allowlist of columns and directions (for example {"created_at", "id", "id DESC", ...}) before building the query.

   Failure scenario: sort="(CASE WHEN (SELECT substr(email,1,1) FROM users WHERE id=1)='a' THEN id ELSE total END)" leaks data through the row order. Other crafted values can read across tenants or cause errors.

3. 🔴 Important `lab/billing/checkout.py:27`: Checkout charges the wrong amount. `gateway.charge` expects an integer number of cents (`amount_cents`), but `checkout` passes a float in dollars from `apply_discount`. Fix: work in Decimal and pass `to_cents(to_money(...))` to `gateway.charge`.

   Failure scenario: A $19.99 invoice calls charge(19.99). The processor reads that as 19.99 cents, about $0.20, instead of 1999 cents, so customers are badly undercharged. A real API might reject the non-integer value instead.

4. 🔴 Important `lab/billing/checkout.py:27`: A timeout can charge the customer more than once. The retry loop calls `gateway.charge` with no idempotency key, but GatewayTimeout says the charge may already have been captured and that retrying is only safe with a key. Each retry after a timeout can capture a new charge. Fix: create one idempotency key per checkout (for example from the invoice id) and pass it on every attempt.

   Failure scenario: FakeGateway(timeouts_after_capture=1): attempt 1 captures ch_1 and raises a timeout, attempt 2 captures ch_2. gateway.captured then has two charges for one invoice. The new test_checkout_retries_after_timeout runs exactly this path and passes without noticing.

5. 🔴 Important `lab/users/notify.py:10`: `receipt_message` now crashes with AttributeError for an unknown user. `get_user` used to raise UserNotFound and now returns None, but `receipt_message` still reads `user.email` without checking. `UserNotFound` is still defined but nothing raises it any more, so callers that catch it never see it. Fix: check for None in `receipt_message` and raise UserNotFound, or keep the old raising behavior of `get_user` and add a separate optional lookup.

   Failure scenario: receipt_message(conn, 999, 7, "19.99") raises AttributeError: 'NoneType' object has no attribute 'email' instead of UserNotFound.

6. 🔴 Important `lab/billing/checkout.py:22`: An invoice that is already paid can be charged again. `checkout` never checks `invoice["status"]` before charging, so a repeated or concurrent checkout charges the card again and marks the invoice paid again. Fix: refuse to charge when the status is not 'open', and ideally make the paid transition atomic, for example `UPDATE ... WHERE status='open'` and check the rowcount.

   Failure scenario: checkout(conn, gw, inv) twice: the second call captures a second charge for the same paid invoice.

7. 🔴 Important `lab/billing/checkout.py:13`: Discounts are calculated with binary floats and Python's `round`, so amounts can be off by a cent. `apply_discount` converts the Decimal total to float and calls `round(..., 2)`, which rounds half-to-even on inexact binary values, while the rest of the code uses ROUND_HALF_UP on Decimal. Fix: compute in Decimal (`total * (100 - percent) / 100`) and round with `to_money`, returning a Decimal.

   Failure scenario: apply_discount(Decimal("2.675"), 0) returns 2.67 instead of 2.68. Other totals and percents whose exact result ends in 5 also round the wrong way, so the customer is charged one cent off.

8. 🔴 Important `lab/billing/checkout.py:12`: The discount percent is never validated, so the charge can be negative or inflated. A `discount_percent` above 100 gives a negative amount, and a negative percent raises the price. Fix: reject any `percent` outside 0..100 with a ValueError.

   Failure scenario: checkout(conn, gw, inv, discount_percent=150) on a $20 invoice calls charge(-10.0), and the invoice is marked paid.

9. 🔴 Important `lab/users/repo.py:51`: Two signups for the same username can both succeed. `signup` checks for the name and then inserts it, and the users table has no UNIQUE constraint on (tenant_id, username), so two requests at once can both pass the check. Fix: add a UNIQUE(tenant_id, username) constraint and turn the resulting IntegrityError into UsernameTaken.

   Failure scenario: Two concurrent signup(conn, 1, "ben", ...) calls both see no existing "ben" and both insert, leaving duplicate usernames in tenant 1.

10. 🔴 Important `lab/billing/checkout.py:34`: If marking the invoice paid fails, the customer has been charged but the invoice stays open. `mark_paid` runs after the charge with no error handling and no commit, so a failure there leaves the charge with no record of it. Retrying checkout then charges again, because no idempotency key is used. Fix: commit the paid status together with the charge id, and handle failure after the charge, for example by recording the charge before the update or refunding it.

    Failure scenario: The gateway captures the charge, then the UPDATE fails or is never committed (for example the connection closes). The invoice still reads 'open', so the next checkout charges the customer again.
