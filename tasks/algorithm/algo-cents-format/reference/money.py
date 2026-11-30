def format_cents(cents):
    sign = "-" if cents < 0 else ""
    c = abs(cents)
    return "%s$%s.%02d" % (sign, format(c // 100, ","), c % 100)


def split_evenly(total_cents, parts):
    if parts < 1 or total_cents < 0:
        raise ValueError("bad arguments")
    base, extra = divmod(total_cents, parts)
    return [base + 1 if i < extra else base for i in range(parts)]
