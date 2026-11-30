def fmt(cents):
    """Format integer cents as 12.34 (negative amounts get a leading minus)."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return "%s%d.%02d" % (sign, cents // 100, cents % 100)
