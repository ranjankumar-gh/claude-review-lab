# Step 2 - /code-review medium

One recorded run. Model output varies between runs; yours will differ.

| Field | Value |
|---|---|
| Command | `/code-review medium main...feature/checkout` |
| Branch | `feature/checkout @ 2e8cc24` |
| Claude Code | 2.1.335 |
| Recorded (UTC) | 2026-12-03T06:55:39Z |
| Wall clock | 43 s |
| Estimated cost | $0.20 (client-side estimate, not a bill) |
| Output tokens | 0 |
| Mode | headless `claude -p`, flags: `--allowedTools Read Grep Glob Bash(git *)` |

## Final report

No CLAUDE.md files exist in the repo, so I have no conventions findings. All ten findings below are correctness bugs, ranked most severe first.

10 findings (10 🔴 Important):

1. 🔴 Important `lab/billing/checkout.py:27`: Customers are charged about 1/100th of what they owe. `checkout` passes `amount`, a float in dollars such as 16.99, to `gateway.charge`, which expects an integer number of cents (`amount_cents: int`). Fix: convert the discounted Decimal with `to_cents(...)` from `lab.billing.money` before calling `charge`.

   Failure scenario: An invoice total of "19.99" with no discount calls gateway.charge(19.99), which captures 19.99 cents (about $0.20) instead of 1999 cents. Every charge is wrong by a factor of 100, and the processor gets a non-integer value.

2. 🔴 Important `lab/billing/checkout.py:25`: A timeout can charge the customer twice. The retry loop calls `gateway.charge(amount)` again after `GatewayTimeout` without an idempotency key. The gateway docs say a timeout may follow a capture and that a retry is only safe with a key. Fix: create one idempotency key per checkout (for example `f"invoice-{invoice_id}"`) and pass it on every attempt. Also make `test_checkout_retries_after_timeout` assert `len(gateway.captured) == 1`.

   Failure scenario: Using FakeGateway(timeouts_after_capture=1): the first attempt captures ch_1 and then raises a timeout. The retry captures ch_2, so the customer pays twice. The new test passes because it never checks `gateway.captured`.

3. 🔴 Important `lab/billing/invoices.py:71`: One tenant can be shown another tenant's invoices. The cache key for `list_invoices` is `("invoices", status, page, sort)` and leaves out `tenant_id`, and the memo store is process-wide. Fix: add `tenant_id` to the cache key. The cache is also not keyed per connection or database, so consider scoping it to the connection too.

   Failure scenario: list_invoices(conn, tenant_id=1) fills the cache. Then list_invoices(conn, tenant_id=2) with the same status, page and sort returns tenant 1's cached rows. That leaks billing data across tenants.

4. 🔴 Important `lab/billing/invoices.py:66`: The `sort` argument allows SQL injection. It is put straight into the query with an f-string (`ORDER BY {sort}`), and the tests pass raw SQL such as "id DESC", which suggests callers will pass user input through. Fix: map allowed sort keys to fixed ORDER BY clauses (for example {"created_at": "created_at", "-id": "id DESC"}) and reject anything else.

   Failure scenario: sort="(CASE WHEN (SELECT substr(email,1,1) FROM users WHERE id=1)='a' THEN id ELSE -id END)" lets an attacker read other tables through blind ordering. A malformed sort value crashes the request.

5. 🔴 Important `lab/users/notify.py:10`: Sending a receipt for a missing user now crashes with AttributeError instead of the clear `UserNotFound` error. `get_user` now returns None instead of raising, but `receipt_message` still reads `user.email` without checking. Fix: handle None in `receipt_message` (raise `UserNotFound` or return None), or keep `get_user` raising and add a separate `find_user` that returns None.

   Failure scenario: receipt_message(conn, 999, 7, "19.99") raises AttributeError: 'NoneType' object has no attribute 'email'. `UserNotFound` is now dead code, and callers that catch it no longer catch anything.

6. 🔴 Important `lab/billing/checkout.py:22`: Paid or cancelled invoices can be charged again. `checkout` never checks `invoice["status"]` before charging, and `mark_paid` updates the row whatever its current status. Fix: refuse to charge unless the status is 'open', and in `mark_paid` add `AND status = 'open'` and check `rowcount`.

   Failure scenario: Calling checkout(conn, gw, invoice_id) twice, for example when the user double-clicks, captures two charges for one invoice, and both calls return success.

7. 🔴 Important `lab/billing/checkout.py:13`: Discount amounts can come out wrong. `apply_discount` converts the Decimal total to float and rounds with banker's rounding on binary floats. It also accepts any percent, so a negative result or a surcharge is possible. Fix: compute in Decimal (`to_money(total * (100 - percent) / 100)` using ROUND_HALF_UP), return Decimal or cents, and require 0 <= percent <= 100.

   Failure scenario: A total of 10.05 with a 50% discount gives float 5.025, and round(5.025, 2) returns 5.02 instead of 5.03. A percent of 150 gives a negative amount, and -10 charges 10% extra.

8. 🔴 Important `lab/users/repo.py:50`: Duplicate usernames can still be created. `signup` checks `find_by_username` and then inserts in a separate step, and the users table has no UNIQUE(tenant_id, username) constraint, so the check can be raced. Fix: add a unique index on (tenant_id, username) and turn sqlite3.IntegrityError into `UsernameTaken`.

   Failure scenario: Two concurrent signups for 'ben' in tenant 1 both see no existing user, and both insert. Later lookups by username become ambiguous: `find_by_username` returns whichever row comes first.

9. 🔴 Important `lab/billing/checkout.py:33`: A failure after a successful charge can leave the customer charged while the invoice stays open. `mark_paid` runs after the charge and never commits, and nothing records `charge_id` with the invoice. Fix: store the charge id and status in one transaction and commit it, or record the attempt before charging so it can be reconciled.

   Failure scenario: The gateway captures the charge, then `mark_paid` raises (for example, the database is locked) or the connection closes without a commit. The invoice stays 'open' and has no charge reference, so a retry of checkout charges again.

10. 🔴 Important `lab/billing/invoices.py:71`: `list_invoices` can return stale results. The process-global memo is only cleared by `create_invoice` and `mark_paid`. Any other write to invoices, and any other connection or database, gets old cached pages. Fix: scope the cache to the connection or database, or clear it on every invoice write, including status changes made elsewhere.

    Failure scenario: Two databases (for example two tenants' shards, or two test connections without memo.clear) share cached pages: list_invoices on db B returns rows cached from db A.
