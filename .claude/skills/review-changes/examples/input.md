# Example input — review-changes

A small Python service. The developer staged a change that adds a `status`
filter to order listing and "simplifies" two other spots.

**Prompt typed in Claude Code:** `/review-changes`

**Staged diff (`git diff --staged`):**

```diff
diff --git a/app/orders.py b/app/orders.py
index 7571096..60bf7fa 100644
--- a/app/orders.py
+++ b/app/orders.py
@@ -7,19 +7,20 @@ def get_db():
     return sqlite3.connect("shop.db")
 
 
-def list_orders(customer_id, page=1):
+def list_orders(customer_id, page=1, status=None):
     db = get_db()
-    offset = (page - 1) * PAGE_SIZE
-    rows = db.execute(
+    offset = page * PAGE_SIZE
+    query = (
         "SELECT id, total, status FROM orders WHERE customer_id = ? "
-        "ORDER BY created_at DESC LIMIT ? OFFSET ?",
-        (customer_id, PAGE_SIZE, offset),
-    ).fetchall()
-    db.close()
+    )
+    if status:
+        query += f"AND status = '{status}' "
+    query += "ORDER BY created_at DESC LIMIT ? OFFSET ?"
+    rows = db.execute(query, (customer_id, PAGE_SIZE, offset)).fetchall()
     return [{"id": r[0], "total": r[1], "status": r[2]} for r in rows]
 
 
 def apply_discount(total, percent):
-    if percent < 0 or percent > 100:
-        raise ValueError("percent must be between 0 and 100")
+    if percent > 100:
+        raise ValueError("percent must be at most 100")
     return round(total * (100 - percent) / 100, 2)
```
