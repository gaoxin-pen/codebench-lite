class Line:
    """One order line. `unit_cents` >= 0 and `qty` >= 1, both ints."""

    def __init__(self, sku, unit_cents, qty):
        if type(unit_cents) is not int or unit_cents < 0:
            raise ValueError("unit_cents must be an int >= 0")
        if type(qty) is not int or qty < 1:
            raise ValueError("qty must be an int >= 1")
        self.sku = sku
        self.unit_cents = unit_cents
        self.qty = qty
