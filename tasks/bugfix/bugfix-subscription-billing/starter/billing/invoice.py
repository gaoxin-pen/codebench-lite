"""Invoice assembly.

Rules, in order:
1. ``subtotal`` is the sum of all line amounts (credit lines are negative).
2. A percentage discount applies to the sum of the *positive* lines, then a
   fixed discount, which can never make the discounted base negative.
3. The discount is spread over the positive lines proportionally to their
   amounts (``split_cents``); negative lines are never discounted.
4. Tax is computed once on the invoice's net total, not per line.
"""

from dataclasses import dataclass

from .money import percent_of, split_cents


@dataclass
class Line:
    description: str
    amount_cents: int


def build_invoice(lines, discount_bps=0, fixed_discount_cents=0, tax_bps=0):
    subtotal = sum(l.amount_cents for l in lines)
    positive = [max(l.amount_cents, 0) for l in lines]
    base = sum(positive)

    discount = 0
    net = list(l.amount_cents for l in lines)
    if base > 0:
        percent_part = percent_of(base, discount_bps)
        fixed_part = min(fixed_discount_cents, base - percent_part)
        discount = percent_part + fixed_part
        shares = split_cents(discount, positive)
        net = [l.amount_cents - s for l, s in zip(lines, shares)]

    net_total = sum(net)
    tax = percent_of(max(net_total, 0), tax_bps)
    return {
        "subtotal": subtotal,
        "discount": discount,
        "net_lines": net,
        "tax": tax,
        "total": net_total + tax,
    }
