# Step 9 - /simplify

One recorded run. Model output varies between runs; yours will differ.

| Field | Value |
|---|---|
| Command | `/simplify main...fix-attempt` |
| Branch | `fix-attempt @ e81a539` |
| Claude Code | 2.1.335 |
| Recorded (UTC) | 2026-12-03T07:16:25Z |
| Wall clock | 89 s |
| Estimated cost | $1.33 (client-side estimate, not a bill) |
| Output tokens | 4341 |
| Mode | headless `claude -p`, flags: `--allowedTools Read Grep Glob Bash(git *) Bash(python *) Bash(.venv/Scripts/python.exe *) Bash(.venv/Scripts/python *) Bash(pytest *) --permission-mode acceptEdits` |

## Final report

I applied the cleanups from the four reviews; the 17 tests pass. I haven't committed anything.

**Fixed**
- **Signup checked for a taken username twice** (`lab/users/repo.py`): `signup` looked the username up before inserting and also caught the error from the unique index. I removed the lookup, so the unique index on tenant and username is the only check. That saves a query per signup. `find_by_username` had no other caller, so I deleted it.
- **`create_user` re-read the row it had just inserted** (`lab/users/repo.py`): it now builds the `User` from its own inputs and the new row id. That drops a second copy of `get_user`'s query and one database round trip.
- **Each uncached page view ran an extra count query** (`lab/billing/invoices.py`): `list_invoices` counted the tenant's invoices only to return `[]` for out-of-range pages. A page past the end already comes back empty, so I removed the count and `page_count` and kept only a `page < 1` check, which also skips the cache.
- **`SORT_ORDERS`** (`lab/billing/invoices.py`): it was a dict mapping each value to itself. It's now a `frozenset` allowlist used directly in the `ORDER BY`.
- **No index for invoice listing** (`lab/db.py`): I added an index on `(tenant_id, status, created_at)`, which matches the listing's filter and sort.
- **Checkout parsed the total by hand** (`lab/billing/checkout.py`): it used a bare `Decimal(...)`; it now uses the shared `to_money` helper, as the house money rule asks.
- **Checkout retry loop** (`lab/billing/checkout.py`): marking the invoice paid and returning now happen inside the loop right after a successful charge, instead of `break` plus code after the loop.

**Skipped**
- **Revert `get_user` to raising, or add a `require_user` helper:** returning `None` is the stated intent of commit 10128c8, and `notify.py` is the only caller that needs the check.
- **Whole-cache clearing on every invoice write:** `create_invoice` and `mark_paid` each empty the cache for every tenant. Clearing only one tenant, or capping the cache's size, needs changes to `lab/cache/memo.py`, which is outside this diff.
- **Delete `get_invoices`:** only a test calls it today, but it's a new, tested feature, so removing it is a product decision.
- **Make `_row_to_user` accept `None`:** with `find_by_username` gone, only `get_user` uses that pattern, so there's nothing left to share.

Two reviewers also raised possible bugs, which `/code-review` should check:
- **Shared cache across databases:** the invoice cache key doesn't say which database a result came from, so two connections could get each other's results.
- **Over-strict sort check:** the stricter allowlist check on `sort` may reject callers that worked before.
