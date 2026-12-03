# Step 4 - /security-review

One recorded run. Model output varies between runs; yours will differ.

| Field | Value |
|---|---|
| Command | `/security-review` |
| Branch | `security-check @ 2e8cc24` |
| Claude Code | 2.1.335 |
| Recorded (UTC) | 2026-12-03T07:11:10Z |
| Wall clock | 139 s |
| Estimated cost | $1.52 (client-side estimate, not a bill) |
| Output tokens | 983 |
| Mode | headless `claude -p`, flags: `--allowedTools Read Grep Glob Bash(git *) Bash(python *) Bash(.venv/Scripts/python.exe *) Bash(.venv/Scripts/python *) Bash(pytest *)` |

## Final report

# Vuln 1: Cross-tenant data exposure: `lab/billing/invoices.py:71`

* Severity: High
* Category: `authorization_bypass` / `cross_tenant_data_exposure`
* Confidence: 9/10
* Description: `list_invoices` caches its results with `memo.cached(("invoices", status, page, sort), query)`. The key leaves out `tenant_id`, even though the query inside `query()` filters on `tenant_id` (lines 58–68). `memo` keeps its entries in one module-level dict (`_store` in `lab/cache/memo.py:7`) with no expiry and no per-request scope. It is cleared only when `create_invoice` or `mark_paid` runs. So whichever tenant first lists a given status/page/sort fills the cache entry, and every other tenant asking for the same status/page/sort gets that tenant's rows until the next write. The query is never run against their own data. The new tests only use tenant 1, so they don't catch this.
* Exploit Scenario: Tenant A opens their invoice list, which calls `list_invoices(conn, 1)` with the default status, page and sort. Shortly after, a user in tenant B opens their own list, which calls `list_invoices(conn, 2)`. The key `("invoices", "open", 1, "created_at")` is already cached, so tenant B sees tenant A's invoices: ids, user_ids, totals and timestamps. No special input is needed; normal use with default parameters is enough. An attacker can also aim at other pages or statuses by changing `page` and `status`, and the leak repeats each time the cache is cleared and refilled.
* Recommendation: Add `tenant_id` to the cache key, for example `memo.cached(("invoices", tenant_id, status, page, sort), query)`. Since the cache is process-wide, also consider adding a connection or database identifier to the key. Add a regression test that lists invoices for two tenants one after the other and checks that each sees only its own rows.

---

The process: one sub-task looked for vulnerabilities, then a separate sub-task checked each candidate for false positives. Three candidates scored below 8 and were filtered out:

| Candidate | Location | Score | Why it was dropped |
|---|---|---|---|
| SQL injection through the `sort` argument, which is pasted into `ORDER BY` | `invoices.py:66` | 7 | No route or caller passes user input to `sort` yet; it becomes High once one does. |
| Duplicate charges from retrying without an idempotency key, plus float dollars sent where the gateway expects integer cents | `checkout.py:25-31` | 7 | Real money bugs, but gateway timeouts trigger them, not an attacker. |
| No limits on `discount_percent` | `checkout.py:12-13` | 3 | Nothing outside the tests sets the discount, so there is no attacker-controlled path. |
