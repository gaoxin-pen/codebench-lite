from .money import fmt


def render_receipt(result):
    rows = []
    for p in result["lines"]:
        row = "%s x%d %s" % (p["sku"], p["qty"], fmt(p["total_cents"]))
        if p.get("discount_cents", 0) > 0:
            row += " (-%s)" % fmt(p["discount_cents"])
        rows.append(row)
    if result.get("tax_cents", 0) > 0:
        rows.append("SUBTOTAL %s" % fmt(result["subtotal_cents"]))
        rows.append("TAX %s" % fmt(result["tax_cents"]))
    rows.append("TOTAL %s" % fmt(result["total_cents"]))
    return "\n".join(rows)
