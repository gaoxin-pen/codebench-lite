from .errors import InvalidCoupon, UnknownSku


class Cart:
    """A cart of items; all money is in integer cents."""

    def __init__(self, prices, coupons=None):
        self._prices = dict(prices)
        self._coupons = dict(coupons or {})
        self._coupon = None
        self._qty = {}

    def add(self, sku, qty=1):
        if sku not in self._prices:
            raise UnknownSku(sku)
        if qty <= 0:
            raise ValueError("qty must be positive")
        self._qty[sku] = self._qty.get(sku, 0) + qty

    def remove(self, sku):
        self._qty.pop(sku, None)

    def quantity(self, sku):
        return self._qty.get(sku, 0)

    def subtotal(self):
        return sum(self._prices[s] * q for s, q in self._qty.items())

    def apply_coupon(self, code):
        if code not in self._coupons:
            raise InvalidCoupon(code)
        self._coupon = self._coupons[code]

    def remove_coupon(self):
        self._coupon = None

    def discount(self):
        if self._coupon is None:
            return 0
        kind, n = self._coupon
        sub = self.subtotal()
        if kind == "percent":
            return sub * n // 100
        return min(n, sub)

    def total(self):
        return self.subtotal() - self.discount()
