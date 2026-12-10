# Example input — commit-message

**Prompt typed in Claude Code:** `/commit-message`

**Recent history (`git log --oneline -3`):**
```
766bad9 docs: describe coupon types in README
2982279 fix(cart): round totals to cents
0216eba feat(cart): support percent and fixed coupons
```

**Staged diff (`git diff --staged`):**
```diff
diff --git a/src/cart.js b/src/cart.js
index 5fc551a..cf85ef4 100644
--- a/src/cart.js
+++ b/src/cart.js
@@ -2,6 +2,9 @@ export function cartTotal(items, coupon) {
   let subtotal = 0;
   for (const item of items) subtotal += item.price * item.qty;
   if (coupon && coupon.type === "percent") subtotal = subtotal * (1 - coupon.value / 100);
-  if (coupon && coupon.type === "fixed") subtotal = subtotal - coupon.value;
+  if (coupon && coupon.type === "fixed") subtotal = Math.max(0, subtotal - coupon.value);
+  if (coupon && coupon.minSubtotal && subtotal < coupon.minSubtotal) {
+    throw new Error(`coupon requires a subtotal of at least ${coupon.minSubtotal}`);
+  }
   return Math.round(subtotal * 100) / 100;
 }
```
