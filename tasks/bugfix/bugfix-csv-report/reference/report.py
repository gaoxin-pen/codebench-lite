"""Spending report from CSV text."""

from decimal import Decimal, InvalidOperation

from csvlite import parse_line


def parse_amount(text):
    """Convert a decimal string such as "12.5" to integer cents (1250).

    The conversion is exact: "0.29" is 29 cents, "-1.25" is -125, "3" is 300.
    Surrounding whitespace is ignored (" 2.10 " is 210). At most two decimal
    places are allowed. Anything else (empty, not a number, "nan"/"inf", or
    more than two decimals) raises ValueError.
    """
    try:
        value = Decimal(text.strip())
    except InvalidOperation:
        raise ValueError("not a number: %r" % text)
    if not value.is_finite() or value.as_tuple().exponent < -2:
        raise ValueError("bad amount: %r" % text)
    return int(value * 100)


def summarize(csv_text):
    """Total the "amount" column per "category".

    The first line is a header; it must contain the columns "category" and
    "amount" (in any position, other columns are allowed). Blank lines are
    skipped. A data row whose number of fields differs from the header's
    raises ValueError mentioning its 1-based line number.

    Returns a list of (category, total_cents, row_count) tuples sorted by
    total_cents descending; categories with equal totals are sorted by name
    ascending.
    """
    lines = csv_text.splitlines()
    header = parse_line(lines[0])
    cat_col = header.index("category")
    amount_col = header.index("amount")
    totals = {}
    for number, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        fields = parse_line(line)
        if len(fields) != len(header):
            raise ValueError("line %d: expected %d fields" % (number, len(header)))
        total, count = totals.get(fields[cat_col], (0, 0))
        totals[fields[cat_col]] = (total + parse_amount(fields[amount_col]), count + 1)
    rows = [(name, total, count) for name, (total, count) in totals.items()]
    rows.sort(key=lambda row: (-row[1], row[0]))
    return rows
