# Step 8 - /code-review medium --fix

One recorded run. Model output varies between runs; yours will differ.

| Field | Value |
|---|---|
| Command | `/code-review medium --fix main...fix-attempt` |
| Branch | `fix-attempt @ b38bb78` |
| Claude Code | 2.1.335 |
| Recorded (UTC) | 2026-12-03T07:15:18Z |
| Wall clock | 65 s |
| Estimated cost | $0.37 (client-side estimate, not a bill) |
| Output tokens | 0 |
| Mode | headless `claude -p`, flags: `--allowedTools Read Grep Glob Bash(git *) Bash(python *) Bash(.venv/Scripts/python.exe *) Bash(.venv/Scripts/python *) Bash(pytest *) --permission-mode acceptEdits` |

## Final report

I found 9 problems in `main...fix-attempt` and fixed all of them in the working tree. All 17 tests pass with the project's `.venv`. Nothing is committed, and I added no new tests.

9 findings (8 🔴 Important, 1 🟡 Nit):

1. 🔴 Important `lab/billing/checkout.py:27`: Customers can be charged several times for one invoice. checkout() retries gateway.charge() after GatewayTimeout without an idempotency key, and the gateway warns that a timed-out charge may already have gone through. Fix: send the same idempotency key (e.g. f"invoice-{invoice_id}") on every attempt.

   Failure scenario: FakeGateway(timeouts_after_capture=1): the first attempt captures ch_1 and then times out, the retry captures ch_2, so the customer pays twice. test_checkout_retries_after_timeout passes without noticing.

2. 🔴 Important `lab/billing/checkout.py:27`: The card is charged a dollar float where the gateway expects whole cents. gateway.charge(amount_cents: int) is given apply_discount()'s output, for example 16.99. Fix: convert with lab.billing.money.to_cents(amount) before charging.

   Failure scenario: A $19.99 invoice with 15% off sends 16.99 to charge(), which is read as about 17 cents instead of 1699.

3. 🔴 Important `lab/billing/invoices.py:71`: One tenant can see another tenant's invoices. The list_invoices cache key is ("invoices", status, page, sort) and leaves out tenant_id, so whichever tenant asks first fills the shared cache entry. Fix: add tenant_id to the cache key.

   Failure scenario: Tenant 1 lists page 1, then tenant 2 lists page 1 and gets tenant 1's rows back from the cache.

4. 🔴 Important `lab/billing/invoices.py:65`: The sort parameter allows SQL injection. It is put straight into the ORDER BY clause through an f-string. Fix: only accept sort values from an allowlist.

   Failure scenario: sort="(CASE WHEN (SELECT substr(email,1,1) FROM users LIMIT 1)='a' THEN id ELSE -id END)" leaks data through the row order. A malformed sort string raises sqlite3.OperationalError.

5. 🔴 Important `lab/users/notify.py:9`: Building a receipt for an unknown user now crashes with an unclear error. get_user() returns None instead of raising UserNotFound, but receipt_message() still reads user.email straight away. Fix: check for None and raise UserNotFound.

   Failure scenario: receipt_message(conn, 999, 7, "1.00") raises AttributeError: 'NoneType' object has no attribute 'email'.

6. 🔴 Important `lab/billing/checkout.py:22`: An invoice that is already paid can be charged again. checkout() never looks at invoice['status'] before charging. Fix: raise if the status is already 'paid'.

   Failure scenario: Calling checkout() twice on the same invoice, for example on a double-click, captures two charges.

7. 🔴 Important `lab/billing/checkout.py:12`: A discount outside 0 to 100 gives a negative or inflated charge. apply_discount() does not check percent. Fix: raise ValueError when percent is outside 0..100.

   Failure scenario: discount_percent=150 gives -9.995; discount_percent=-50 charges 150% of the total.

8. 🔴 Important `lab/users/repo.py:51`: Two simultaneous signups can create the same username in a tenant. signup() checks first and inserts afterwards, and the users table has no unique constraint to catch the second insert. Fix: add a UNIQUE(tenant_id, username) index and turn IntegrityError into UsernameTaken.

   Failure scenario: Two requests for 'ben' in tenant 1 both pass find_by_username, and two 'ben' rows are inserted.

9. 🟡 Nit `lab/billing/checkout.py:13`: Money is handled as a float here, which breaks the house rule. apply_discount converts the Decimal total to float and returns a float. Fix: keep it as Decimal and round with to_money.

   Failure scenario: Breaks CLAUDE.md: "Money is always `decimal.Decimal`, never `float`. Convert to integer cents only at the payment gateway boundary, with `lab.billing.money.to_cents`." Binary rounding can also be off by a cent.

**What I changed:**
- **`lab/billing/checkout.py`:**
  - `apply_discount` now returns a Decimal and rejects a percent outside 0 to 100.
  - `checkout()` converts the amount with `to_cents` and sends the idempotency key `invoice-{id}` on every attempt.
  - Paying an already-paid invoice now raises a new `InvoiceAlreadyPaid` error.
- **`lab/billing/invoices.py`:**
  - The cache key now includes `tenant_id`.
  - `sort` must be one of `created_at`, `created_at DESC`, `id` or `id DESC`; anything else raises `ValueError`.
  - I left out sorting by `total`: totals are stored as text, so they would sort as strings, not numbers.
- **`lab/users/notify.py`:** raises `UserNotFound` when the user doesn't exist.
- **`lab/db.py` and `lab/users/repo.py`:** a unique index on `(tenant_id, username)`, and `signup()` turns the database's duplicate error into `UsernameTaken`. This touches the schema in `db.py`, which the branch didn't change. An existing database that already has duplicate usernames will fail to create the index until they are removed.
- **`tests/test_checkout.py`:** the discount test now expects `Decimal("16.99")`.

**Skipped:** none.

`test_checkout_retries_after_timeout` still only checks that the invoice ends up paid, not that just one charge was taken. It would not catch the double charge coming back, so it's worth tightening.
