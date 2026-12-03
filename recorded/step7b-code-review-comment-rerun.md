# Step 7 - --comment run a second time on the same PR

One recorded run. Model output varies between runs; yours will differ.

| Field | Value |
|---|---|
| Command | `/code-review medium --comment 1` |
| Branch | `fix-attempt @ e81a539` |
| Claude Code | 2.1.335 |
| Recorded (UTC) | 2026-12-03T07:51:33Z |
| Wall clock | 81 s |
| Estimated cost | $0.45 (client-side estimate, not a bill) |
| Output tokens | 0 |
| Mode | headless `claude -p`, flags: `--allowedTools Read Grep Glob Bash(git *) Bash(gh *)` |

## Final report

I reviewed GitHub PR 1 from its diff (`gh pr diff 1`) and found 7 important bugs and 2 nits. I posted all 9 as inline comments with `gh api`, because the inline-comment tool wasn't available in this session. All 9 posts returned a comment link. Nothing in the local checkout was changed. For context I used only base-branch files (`gateway.py`, `money.py`, `cache/memo.py`, `notify.py`, `db.py`), not the locally modified copies.

The worst problems are in checkout: it charges the card in dollars where the gateway expects cents, it can charge twice on a timeout, and it can charge an invoice that is already paid.

10 findings (8 🔴 Important, 2 🟡 Nit):

1. 🔴 Important `lab/billing/invoices.py:71`: Users of one tenant can see another tenant's invoices. The cache key in list_invoices is ("invoices", status, page, sort) with no tenant_id, so whichever tenant asks first fills the entry and every other tenant gets that cached page back. Fix: put tenant_id in the key, for example ("invoices", tenant_id, status, page, sort).

   Failure scenario: Tenant 1 calls list_invoices(conn, 1). Then tenant 2 calls list_invoices(conn, 2) and gets tenant 1's rows from the cache.

2. 🔴 Important `lab/billing/checkout.py:27`: Customers are charged the wrong amount. checkout passes apply_discount's float dollar value (for example 19.99) to gateway.charge, but charge takes integer cents (amount_cents: int). Fix: keep the amount as a Decimal and pass lab.billing.money.to_cents(amount) to charge.

   Failure scenario: A $19.99 invoice with no discount calls charge(19.99). That is about 20 cents instead of 1999 cents.

3. 🔴 Important `lab/billing/checkout.py:29`: A gateway timeout can charge the customer twice. The retry loop calls gateway.charge again after GatewayTimeout without an idempotency_key, and GatewayTimeout's docstring says a retry is only safe with one. Fix: create one idempotency key per checkout (for example from invoice_id) and send the same key on every attempt.

   Failure scenario: FakeGateway(timeouts_after_capture=1) captures ch_1 and then times out. The retry captures ch_2, so one invoice has two charges. The new test passes without checking this.

4. 🔴 Important `lab/billing/invoices.py:66`: A caller can run arbitrary SQL through the sort argument. list_invoices pastes sort straight into the SQL with an f-string (ORDER BY {sort}). Fix: check sort against an allowlist of columns and ASC/DESC.

   Failure scenario: A subquery in sort leaks data from users through the row order. Malformed input raises OperationalError.

5. 🔴 Important `lab/users/repo.py:27`: Sending a receipt to an unknown user now crashes with AttributeError instead of a clear UserNotFound. get_user returns None for missing ids, but its caller receipt_message in lab/users/notify.py still reads user.email with no check. UserNotFound is still defined but nothing raises it any more. Fix: raise UserNotFound in receipt_message when the user is None, or keep a raising lookup for callers that need a user.

   Failure scenario: receipt_message(conn, 999, 7, "19.99") raises AttributeError: 'NoneType' object has no attribute 'email'.

6. 🔴 Important `lab/billing/checkout.py:22`: An invoice that is already paid can be charged again. checkout charges without checking invoice["status"], and mark_paid sets 'paid' without checking the old status. Fix: refuse unless status is 'open', ideally by claiming the invoice in the database first (UPDATE ... WHERE id=? AND status='open', then check rowcount).

   Failure scenario: Calling checkout twice on the same invoice, or two concurrent requests, charges the card twice.

7. 🔴 Important `lab/users/repo.py:51`: Two people can sign up with the same username in the same tenant. signup checks for the username and then inserts in a separate step, and the users table has no UNIQUE(tenant_id, username) constraint. Fix: add the constraint in lab/db.py and turn sqlite3.IntegrityError into UsernameTaken.

   Failure scenario: Two concurrent signup(conn, 1, "ben", ...) calls both pass the check and both insert, leaving duplicate usernames.

8. 🔴 Important `lab/billing/checkout.py:12`: Any discount_percent is accepted, so a caller can charge a negative amount or add a surcharge. Neither apply_discount nor checkout checks the value. Fix: raise ValueError unless 0 <= percent <= 100.

   Failure scenario: discount_percent=150 on $19.99 gives -9.995, so a negative amount is charged. discount_percent=-50 overcharges by 50%.

9. 🟡 Nit `lab/billing/checkout.py:13`: This breaks the house rule on money types. apply_discount turns the Decimal into a float and returns a float, and tests/test_checkout.py compares it with the float 16.99. Fix: return a Decimal using to_money and compare with Decimal("16.99") in the test.

   Failure scenario: Breaks this rule in CLAUDE.md (repo root): "Money is always `decimal.Decimal`, never `float`. Convert to integer cents only at the payment gateway boundary, with `lab.billing.money.to_cents`." Rounding a float can also be off by a cent at half-cent values.

10. 🟡 Nit `lab/billing/invoices.py:71`: Invoice lists can be stale or corrupted by callers. memo.cached keeps one global store with no connection in the key and hands every caller the same list object, and only create_invoice and mark_paid clear it. Fix: return copies, and either key the cache by connection or database or clear it on every write path.

    Failure scenario: A caller changes the returned list or a row dict, and the next list_invoices call returns the changed data. Two separate databases (for example two test databases) share cached pages.
