"""Mid-period plan changes."""

from .money import mul_div_round


def remaining_fraction(period_start, period_end, change_date):
    """Return ``(remaining_days, period_days)``.

    The period is half-open, so the day of the change is the first day billed
    at the new rate: changing on ``period_start`` leaves the whole period.
    """
    period_days = (period_end - period_start).days
    remaining = (period_end - change_date).days
    return remaining, period_days


def change_charge(old_amount, new_amount, period_start, period_end, change_date):
    """Net cents to bill now for switching from ``old_amount`` to ``new_amount``
    per period on ``change_date``: the new plan's share of the remaining days
    minus the credit for the unused share of the old plan. Both shares are
    rounded separately (half-up) before subtracting.
    """
    if not period_start <= change_date < period_end:
        raise ValueError("change date outside the period")
    remaining, days = remaining_fraction(period_start, period_end, change_date)
    charge = mul_div_round(new_amount, remaining, days)
    credit = mul_div_round(old_amount, remaining, days)
    return charge - credit
