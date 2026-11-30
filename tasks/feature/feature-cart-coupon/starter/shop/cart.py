from .errors import UnknownSku


class Cart:
    """A cart of items; all money is in integer cents."""

    def __init__(self, prices):
        self._prices = dict(prices)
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

    def total(self):
        return self.subtotal()
