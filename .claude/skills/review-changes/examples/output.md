<!-- Real output from Claude Code 2.1.334 (model: sonnet), run headless with
     claude -p "/review-changes"
     on the files shown in input.md. Content not rewritten. Test-harness file names trimmed, marked "…". -->

## Review: staged changes (1 file, +10 −9)

**Verdict:** Block

No callers or tests for either function exist in the repo, so I couldn't check any caller against the new behavior.

### Findings
1. **[Critical] SQL injection through `status`** — `app/orders.py:17`
   What: `status` is interpolated into the SQL with an f-string, while the other values use `?` placeholders.
   Trigger: `status="x' OR '1'='1"` returns every customer's orders, because the `AND` clause is bypassed. A `UNION SELECT` payload could also read other tables. If `status` comes from a query parameter, this is exploitable.
   Fix: Build the query with a placeholder and pass the value as a parameter:
   ```python
   params = [customer_id]
   if status:
       query += "AND status = ? "
       params.append(status)
   query += "ORDER BY created_at DESC LIMIT ? OFFSET ?"
   params += [PAGE_SIZE, offset]
   rows = db.execute(query, params).fetchall()
   ```

2. **[High] Pagination skips the first page** — `app/orders.py:12`
   What: The offset changed from `(page - 1) * PAGE_SIZE` to `page * PAGE_SIZE`. The default `page=1` now gives offset 20, so the newest 20 orders are never returned.
   Trigger: `list_orders(42)` or `list_orders(42, page=1)` skips the first page. `page=0` is the only way to reach it.
   Fix: Restore `offset = (page - 1) * PAGE_SIZE`. Consider rejecting `page < 1`, since a negative offset in SQLite means no offset.

3. **[High] Discount validation removed for negative percent** — `app/orders.py:24`
   What: The `percent < 0` check is gone, so a negative percent now increases the price.
   Trigger: `apply_discount(100, -50)` returns `150.0`. That is a price increase, or a credit exploit if the percent is user-supplied.
   Fix: Restore `if percent < 0 or percent > 100:` and the original error message.

4. **[High] DB connection no longer closed** — `app/orders.py:19`
   What: `db.close()` was removed, and nothing replaces it. Each call opens a new `sqlite3` connection that is never closed, so connections leak until garbage collection. This also holds file handles and locks on `shop.db`.
   Trigger: Any repeated call to `list_orders` on a long-running server.
   Fix: Use `contextlib.closing(get_db())`, or put `db.close()` in a `try/finally`.

5. **[Medium] No tests for the changed behavior** — `app/orders.py:10`
   What: The new `status` filter, the pagination offset, and the discount bounds have no tests. Tests for the offset and the negative percent would have caught findings 2 and 3.
   Fix: Add tests for page 1 returning the newest rows, a status filter that includes a quote character, and `apply_discount` with percent `-1`, `0`, `100` and `101`.

### Not checked
- Callers: none exist in this repo, so I couldn't confirm how `status` or `page` is sourced.
- …

### Good to keep
- Making `status` an optional parameter with a default of `None` keeps existing callers working.
