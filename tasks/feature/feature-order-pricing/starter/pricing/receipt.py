from .money import fmt


def render_receipt(result):
    rows = ["%s x%d %s" % (p["sku"], p["qty"], fmt(p["total_cents"])) for p in result["lines"]]
    rows.append("TOTAL %s" % fmt(result["total_cents"]))
    return "\n".join(rows)
