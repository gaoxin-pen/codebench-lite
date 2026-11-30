"""Stock bookkeeping with per-order reservations."""


class InsufficientStock(Exception):
    """Raised when a reservation asks for more than is available."""

    def __init__(self, sku):
        super().__init__("insufficient stock for %s" % sku)
        self.sku = sku


class Inventory:
    """Tracks on-hand quantities and the quantities reserved by orders.

    * available(sku) = on_hand(sku) - everything reserved for sku by all
      orders. Unknown SKUs have 0 on hand.
    * reserve(order_id, sku, qty) *adds* qty (>= 1, else ValueError) to what
      the order has already reserved for sku. If qty is more than
      available(sku), InsufficientStock(sku) is raised and nothing changes.
    * reserve_many(order_id, lines) reserves a list of (sku, qty) lines
      (a SKU may appear more than once). It is all-or-nothing: if any line
      fails, the order's reservations are exactly what they were before the
      call, and the exception propagates.
    * release(order_id) drops all reservations of the order (stock is not
      touched). Unknown orders are ignored.
    * commit(order_id) ships the order: the reserved quantities are removed
      from on-hand stock and the order's reservations are dropped.
    """

    def __init__(self, stock):
        self._on_hand = dict(stock)
        self._reserved = {}

    def on_hand(self, sku):
        return self._on_hand.get(sku, 0)

    def reserved(self, order_id):
        return dict(self._reserved.get(order_id, {}))

    def available(self, sku):
        held = sum(lines.get(sku, 0) for lines in self._reserved.values())
        return self.on_hand(sku) - held

    def reserve(self, order_id, sku, qty):
        if qty < 1:
            raise ValueError("qty must be at least 1")
        if qty > self.available(sku):
            raise InsufficientStock(sku)
        held = self._reserved.setdefault(order_id, {})
        held[sku] = held.get(sku, 0) + qty

    def reserve_many(self, order_id, lines):
        before = self.reserved(order_id)
        try:
            for sku, qty in lines:
                self.reserve(order_id, sku, qty)
        except Exception:
            if before:
                self._reserved[order_id] = before
            else:
                self._reserved.pop(order_id, None)
            raise

    def release(self, order_id):
        self._reserved.pop(order_id, None)

    def commit(self, order_id):
        for sku, qty in self._reserved.pop(order_id, {}).items():
            self._on_hand[sku] = self.on_hand(sku) - qty
