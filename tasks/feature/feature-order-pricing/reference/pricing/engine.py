def _check_tiers(tiers):
    table = {}
    for sku, pairs in tiers.items():
        seen = {}
        for pair in pairs:
            min_qty, percent = pair
            if type(min_qty) is not int or min_qty < 1:
                raise ValueError("min_qty must be an int >= 1")
            if type(percent) is not int or not 1 <= percent <= 100:
                raise ValueError("percent must be an int in 1..100")
            if min_qty in seen:
                raise ValueError("duplicate min_qty %d for %s" % (min_qty, sku))
            seen[min_qty] = percent
        table[sku] = seen
    return table


def price_order(lines, tiers=None, tax_bps=0):
    """Price a list of Line objects with optional quantity tiers and tax."""
    if type(tax_bps) is not int or tax_bps < 0:
        raise ValueError("tax_bps must be an int >= 0")
    table = _check_tiers(tiers or {})
    priced = []
    for line in lines:
        gross = line.unit_cents * line.qty
        percent = 0
        applicable = [q for q in table.get(line.sku, {}) if q <= line.qty]
        if applicable:
            percent = table[line.sku][max(applicable)]
        discount = (gross * percent + 50) // 100
        net = gross - discount
        priced.append({
            "sku": line.sku,
            "qty": line.qty,
            "unit_cents": line.unit_cents,
            "gross_cents": gross,
            "discount_cents": discount,
            "total_cents": net,
            "tax_cents": (net * tax_bps + 5000) // 10000,
        })
    subtotal = sum(p["total_cents"] for p in priced)
    tax = sum(p["tax_cents"] for p in priced)
    return {"lines": priced, "subtotal_cents": subtotal, "tax_cents": tax,
            "total_cents": subtotal + tax}
