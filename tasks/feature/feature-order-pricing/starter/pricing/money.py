def fmt(cents):
    """Format non-negative integer cents as 12.34."""
    return "%d.%02d" % (cents // 100, cents % 100)
