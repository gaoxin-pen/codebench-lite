"""Invoice totals computed in integer cents."""


def percent_of(cents, percent):
    """Return `percent`% of `cents` as whole cents, rounded half up.

    `percent` is an integer. Example: percent_of(105, 10) == 11 (10.5 rounds up).
    """
    return (cents * percent * 2 + 100) // 200


def invoice_total(lines, discount_percent=0, tax_percent=0):
    """Compute an invoice from `lines`, a list of (unit_price_cents, quantity).

    * subtotal = sum of unit_price_cents * quantity
    * discount = discount_percent% of the subtotal (rounded half up)
    * tax      = tax_percent% of the *discounted* subtotal (rounded half up)
    * total    = subtotal - discount + tax

    Returns a dict with the keys "subtotal", "discount", "tax" and "total",
    all in cents. `discount_percent` must be between 0 and 100 inclusive and
    `tax_percent` must be 0 or more, otherwise ValueError is raised.
    """
    if not 0 <= discount_percent <= 100:
        raise ValueError("discount_percent must be between 0 and 100")
    if tax_percent < 0:
        raise ValueError("tax_percent must not be negative")
    subtotal = sum(price * qty for price, qty in lines)
    discount = percent_of(subtotal, discount_percent)
    tax = percent_of(subtotal - discount, tax_percent)
    return {
        "subtotal": subtotal,
        "discount": discount,
        "tax": tax,
        "total": subtotal - discount + tax,
    }
