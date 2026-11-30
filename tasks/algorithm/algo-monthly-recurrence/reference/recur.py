import calendar
import datetime


def _nth_weekday(year, month, weekday, nth):
    dim = calendar.monthrange(year, month)[1]
    if nth > 0:
        first = datetime.date(year, month, 1)
        day = 1 + (weekday - first.weekday()) % 7 + 7 * (nth - 1)
        if day > dim:
            return None
    else:
        last = datetime.date(year, month, dim)
        day = dim - (last.weekday() - weekday) % 7
    return datetime.date(year, month, day)


def monthly_nth_weekday(start, count, weekday, nth, interval=1, exclude=()):
    if count < 0 or weekday not in range(7) or nth not in (1, 2, 3, 4, 5, -1) or interval < 1:
        raise ValueError("bad arguments")
    excluded = set(exclude)
    out = []
    y, m = start.year, start.month
    while len(out) < count:
        d = _nth_weekday(y, m, weekday, nth)
        if d is not None and d >= start and d not in excluded:
            out.append(d)
        m += interval
        y += (m - 1) // 12
        m = (m - 1) % 12 + 1
    return out
