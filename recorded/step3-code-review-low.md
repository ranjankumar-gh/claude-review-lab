# Step 3 - /code-review low

One recorded run. Model output varies between runs; yours will differ.

| Field | Value |
|---|---|
| Command | `/code-review low main...feature/checkout` |
| Branch | `feature/checkout @ 2e8cc24` |
| Claude Code | 2.1.335 |
| Recorded (UTC) | 2026-12-03T06:56:22Z |
| Wall clock | 9 s |
| Estimated cost | $0.10 (client-side estimate, not a bill) |
| Output tokens | 0 |
| Mode | headless `claude -p`, flags: `--allowedTools Read Grep Glob Bash(git *)` |

## Final report

1. lab/billing/invoices.py:71 — important — The cache key `("invoices", status, page, sort)` leaves out `tenant_id`. After one tenant loads a page, another tenant asking for the same status, page and sort gets the first tenant's cached invoices, which leaks data across tenants. Fix: add `tenant_id` to the memo key.

2. lab/billing/invoices.py:65 — important — `sort` is placed straight into `ORDER BY {sort}` with an f-string. A caller-supplied sort value can inject SQL or break the query. Fix: check `sort` against an allowlist of column/direction pairs before using it.

3. lab/billing/checkout.py:27 — important — The loop retries `gateway.charge(amount)` after `GatewayTimeout` with no idempotency key. If the timeout happens after the charge was captured (the `timeouts_after_capture` case), the customer is charged twice. Fix: pass an idempotency key tied to `invoice_id`, or check the charge status before retrying.

4. lab/users/repo.py:27 — important — `get_user` now returns `None` instead of raising `UserNotFound`. Existing callers that use the result directly, such as `receipt_message` reading `.email`, will now fail with `AttributeError` instead of the expected error. Fix: keep raising `UserNotFound`, or update every caller to handle `None`.
