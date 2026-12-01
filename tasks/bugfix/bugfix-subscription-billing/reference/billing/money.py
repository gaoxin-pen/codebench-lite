"""Integer-cents arithmetic. Money is never a float outside this module."""


def mul_div_round(amount, num, den):
    """Return ``amount * num / den`` rounded to the nearest integer, halves
    rounded up (away from zero for positive values).

    ``amount``, ``num`` are non-negative ints, ``den`` is a positive int.
    """
    return (2 * amount * num + den) // (2 * den)


def percent_of(cents, bps):
    """``bps`` basis points (1/100 of a percent) of ``cents``, half-up."""
    return mul_div_round(cents, bps, 10000)


def split_cents(total, weights):
    """Split ``total`` cents proportionally to ``weights`` (non-negative ints).

    The parts always add up to exactly ``total``. Every part first gets the
    floor of its exact share; the cents that are left over are handed out one
    each to the parts with the largest fractional remainder (ties go to the
    part that comes first). Raises ValueError if all weights are zero.
    """
    weight_sum = sum(weights)
    if weight_sum <= 0:
        raise ValueError("weights must not all be zero")
    parts = [total * w // weight_sum for w in weights]
    leftover = total - sum(parts)
    order = sorted(range(len(weights)), key=lambda i: (-(total * weights[i] % weight_sum), i))
    for i in order[:leftover]:
        parts[i] += 1
    return parts


def format_cents(cents):
    """Format as dollars with thousands separators: ``123456 -> "$1,234.56"``,
    ``-5 -> "-$0.05"``, ``0 -> "$0.00"``.
    """
    dollars, rest = divmod(abs(cents), 100)
    sign = "-" if cents < 0 else ""
    return "%s$%s.%02d" % (sign, format(dollars, ","), rest)


def parse_cents(text):
    """Parse a decimal money string into integer cents, exactly.

    Accepts an optional leading ``-`` or ``+``, digits, and optionally a ``.``
    followed by one or two digits (``"12"``, ``"12.5"`` = 1250, ``"12.05"``,
    ``".5"`` = 50, ``"-0.05"`` = -5). Surrounding whitespace is ignored.
    Anything else (empty, ``"1."``, ``"1.234"``, ``"1e3"``, ``"--1"``,
    ``"abc"``) raises ValueError.
    """
    s = text.strip()
    sign = 1
    if s[:1] in ("-", "+"):
        sign = -1 if s[0] == "-" else 1
        s = s[1:]
    whole, dot, frac = s.partition(".")
    if not (whole + frac).isdigit() or (dot and not 1 <= len(frac) <= 2) or (not whole and not dot):
        raise ValueError("bad money string: %r" % text)
    if not whole.isdigit() and whole:
        raise ValueError("bad money string: %r" % text)
    return sign * (int(whole or "0") * 100 + int((frac + "0")[:2] if frac else "0"))
