"""Calendar helpers (no time zones, plain ``datetime.date`` values)."""

from datetime import date


def is_leap(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def days_in_month(year, month):
    if month == 2:
        return 29 if is_leap(year) else 28
    return 30 if month in (4, 6, 9, 11) else 31


def add_months(d, n):
    """Return ``d`` moved by ``n`` calendar months.

    If the target month is shorter than ``d.day`` the result is clamped to the
    last day of the target month (Jan 31 + 1 month = Feb 28/29).
    """
    index = d.year * 12 + (d.month - 1) + n
    year, month0 = divmod(index, 12)
    month = month0 + 1
    return date(year, month, min(d.day, days_in_month(year, month)))


def months_between(a, b):
    """Number of whole months from ``a`` to ``b`` (``a <= b``): the largest
    ``k >= 0`` such that ``add_months(a, k) <= b``. For example Jan 31 to
    Feb 29 (leap year) is 1 month, Jan 31 to Feb 28 (non-leap) is 1 month and
    Jan 31 to Feb 27 is 0.
    """
    if b < a:
        raise ValueError("b is before a")
    k = (b.year - a.year) * 12 + (b.month - a.month)
    while k > 0 and add_months(a, k) > b:
        k -= 1
    return k
