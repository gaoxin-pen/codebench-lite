def price_order(lines):
    """Price a list of Line objects.

    Returns {"lines": [...], "subtotal_cents": n, "total_cents": n} where each
    line dict has sku, qty, unit_cents and total_cents.
    """
    priced = []
    for line in lines:
        priced.append({
            "sku": line.sku,
            "qty": line.qty,
            "unit_cents": line.unit_cents,
            "total_cents": line.unit_cents * line.qty,
        })
    subtotal = sum(p["total_cents"] for p in priced)
    return {"lines": priced, "subtotal_cents": subtotal, "total_cents": subtotal}
