<!-- Real output from Claude Code 2.1.334 (model: sonnet), run headless with
     claude -p "/commit-message"
     on the files shown in input.md. Content not rewritten. Nothing trimmed. -->

```
feat(cart): reject coupons below their minimum subtotal

Coupons can now carry a minSubtotal. cartTotal throws when the
subtotal is below it, so callers can show why the coupon was refused.

The check runs after the discount is applied, so it compares the
discounted subtotal, not the pre-discount one.
```
Why this type: the `minSubtotal` check is a new capability that callers can see. It is also the larger part of the diff.

Consider splitting: the diff also contains an unrelated fix. A `fixed` coupon larger than the subtotal no longer gives a negative total, because of the `Math.max(0, …)` clamp. Both changes are in `src/cart.js`, so `git restore --staged` can't separate them. Use `git reset src/cart.js`, then `git add -p src/cart.js` to stage the clamp hunk alone. Commit it as:

```
fix(cart): clamp fixed-coupon totals at zero
```

Then stage the `minSubtotal` check and commit it with the message above.

Check one thing before you commit. If `minSubtotal` is meant to apply to the pre-discount subtotal, move the check above the discount lines. As written, a 20% coupon with `minSubtotal: 100` rejects a $110 cart, because the discounted total is $88.

Nothing has been committed.
