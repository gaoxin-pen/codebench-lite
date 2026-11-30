The `shop` package has a `Cart` that works in integer cents. Add coupon support. Existing behaviour must keep working.

- `Cart(prices, coupons=None)`: `coupons` is an optional dict mapping a code to either `("percent", n)` (n an int, 1..100) or `("fixed", cents)` (a positive int).
- `cart.apply_coupon(code)` activates a coupon. An unknown code raises the new exception `InvalidCoupon` (a subclass of `ShopError`, defined in `shop/errors.py` and importable as `from shop import InvalidCoupon`); the previously active coupon, if any, stays active. Only one coupon is active at a time: applying another replaces it.
- `cart.remove_coupon()` deactivates the coupon; it does nothing if none is active.
- `cart.discount()` returns the discount in cents: 0 without a coupon; for `percent`, `subtotal * n // 100` (integer floor division); for `fixed`, the fixed amount but never more than the subtotal. The discount is always computed from the current subtotal, so it follows later changes to the cart.
- `cart.total()` is now `subtotal() - discount()`.
