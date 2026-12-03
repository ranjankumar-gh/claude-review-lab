# Step 7 - /code-review medium --comment on the draft PR

One recorded run. Model output varies between runs; yours will differ.

| Field | Value |
|---|---|
| Command | `/code-review medium --comment 1` |
| Branch | `feature/checkout @ b38bb78` |
| Claude Code | 2.1.335 |
| Recorded (UTC) | 2026-12-03T07:13:30Z |
| Wall clock | 106 s |
| Estimated cost | $0.50 (client-side estimate, not a bill) |
| Output tokens | 0 |
| Mode | headless `claude -p`, flags: `--allowedTools Read Grep Glob Bash(git *) Bash(python *) Bash(.venv/Scripts/python.exe *) Bash(.venv/Scripts/python *) Bash(pytest *) Bash(gh *)` |

## Final report

I reviewed PR 1 and posted all 10 findings below as inline comments on GitHub. The inline-comment tool wasn't available, so I posted them with `gh api`. The local `feature/checkout` checkout already contains the PR's changes, so I used it for context and left it as it was.

10 findings (8 🔴 Important, 1 🟣 Pre-existing, 1 🟡 Nit):

1. 🔴 Important `lab/billing/invoices.py:71`: One tenant can be shown another tenant's invoices. The `list_invoices` cache key `("invoices", status, page, sort)` leaves out `tenant_id`, and the `memo` cache is shared by the whole process. Fix: add `tenant_id` to the key (and the database, if more than one can be open).

   Failure scenario: Tenant 1 calls list_invoices(conn, 1). Tenant 2 then calls list_invoices(conn, 2) with the same defaults and gets tenant 1's cached rows.

2. 🔴 Important `lab/billing/checkout.py:27`: A gateway timeout can charge the customer more than once. `gateway.charge` is retried after `GatewayTimeout` without an idempotency key, and the gateway's own docstring says the charge may already have been captured. Fix: send one stable key per invoice on every attempt, and have the test assert there is exactly one captured charge.

   Failure scenario: FakeGateway(timeouts_after_capture=1) ends with 2 entries in gateway.captured. The test still passes because it only checks the invoice status.

3. 🔴 Important `lab/billing/checkout.py:23`: The gateway is sent float dollars where it expects integer cents (`charge(amount_cents: int)`). This breaks the CLAUDE.md rule 'Convert to integer cents only at the payment gateway boundary, with `lab.billing.money.to_cents`'. Fix: keep the amount as a Decimal and call `gateway.charge(to_cents(amount), ...)`.

   Failure scenario: A $19.99 invoice is charged as 19.99 'cents' instead of 1999.

4. 🔴 Important `lab/billing/invoices.py:66`: SQL injection through `sort`. It is put into the query with an f-string as `ORDER BY {sort}`. Fix: check it against an allowlist of permitted sort columns.

   Failure scenario: A sort value that holds a subquery or CASE expression runs arbitrary SQL and can leak data from other tenants through the sort order.

5. 🔴 Important `lab/users/repo.py:27`: `get_user` now returns None for an unknown id where it used to raise `UserNotFound`, but its caller `receipt_message` in lab/users/notify.py:9 was not updated and reads `user.email` directly. `UserNotFound` is now never raised. Fix: handle None in `receipt_message`, or keep the raise.

   Failure scenario: receipt_message(conn, 999, ...) raises AttributeError: 'NoneType' object has no attribute 'email'.

6. 🔴 Important `lab/billing/checkout.py:22`: `checkout` charges invoices that are already paid. Nothing checks the status before charging. Fix: if the invoice is already 'paid', refuse or return early before charging.

   Failure scenario: A client retry or double click calls checkout twice on the same invoice, and the card is charged twice.

7. 🔴 Important `lab/billing/checkout.py:13`: `discount_percent` is never checked, so the charge can be negative or higher than the invoice. Fix: reject values outside 0..100.

   Failure scenario: discount_percent=150 sends a negative amount to the gateway. discount_percent=-50 charges 150% of the invoice.

8. 🔴 Important `lab/users/repo.py:51`: `signup` can create duplicate usernames. It checks with `find_by_username` and inserts afterwards, and the schema has no UNIQUE(tenant_id, username) constraint. Fix: add the constraint and turn IntegrityError into UsernameTaken.

   Failure scenario: Two signups for 'ben' in the same tenant at the same time both pass the check, and two users are inserted.

9. 🟣 Pre-existing `lab/billing/invoices.py:40`: `mark_paid` never commits, and neither does `create_invoice`. The paid status can be lost after the card has been charged. Fix: commit inside these functions, or use an explicit transaction that the caller commits.

   Failure scenario: The charge succeeds, then the process exits before a commit, and the invoice still shows as 'open'.

10. 🟡 Nit `lab/billing/checkout.py:12`: `apply_discount` turns the amount into a float and returns a float. This breaks the CLAUDE.md rule 'Money is always `decimal.Decimal`, never `float`'. Fix: compute with Decimal and `to_money`, return Decimal, and update `test_apply_discount`.

    Failure scenario: Breaks the <repo>\CLAUDE.md rule 'Money is always `decimal.Decimal`, never `float`'. Float rounding can also be a cent off: round(2.675, 2) gives 2.67.

The comments are on https://github.com/<you>/claude-review-lab/pull/1.
