"""A subscription bills on a fixed anchor day.

Period ``k`` (k = 0, 1, 2, ...) is the half-open range
``[boundary(k), boundary(k + 1))`` where ``boundary(k)`` is the start date moved
by ``k * interval_months`` calendar months *from the start date itself*, so a
subscription started on Jan 31 renews on Feb 28, Mar 31, Apr 30, ...
"""

from .dates import add_months
from .proration import change_charge


class Subscription:
    def __init__(self, plan, start, seats=1):
        self.plan = plan
        self.start = start
        self.seats = seats

    def boundary(self, k):
        return add_months(self.start, k * self.plan.interval_months)

    def renewal_dates(self, count):
        """The next ``count`` renewal dates after ``start`` (boundaries 1..count)."""
        out = []
        current = self.start
        for _ in range(count):
            current = add_months(current, self.plan.interval_months)
            out.append(current)
        return out

    def period_for(self, on):
        """Return ``(period_start, period_end)`` of the period containing ``on``."""
        if on < self.start:
            raise ValueError("date is before the subscription start")
        k = 0
        while self.boundary(k + 1) <= on:
            k += 1
        return self.boundary(k), self.boundary(k + 1)

    def period_amount(self):
        return self.plan.seat_price_cents * self.seats

    def change_plan(self, new_plan, on, seats=None):
        """Switch to ``new_plan`` (and optionally a new seat count) on ``on``.

        Both plans must have the same interval. Returns the net cents to bill
        now for the rest of the current period: the new amount's share of the
        remaining days minus the credit for the unused share of the old
        amount (see ``proration.change_charge``). The subscription uses the
        new plan and seats afterwards.
        """
        if new_plan.interval_months != self.plan.interval_months:
            raise ValueError("plans must have the same interval")
        start, end = self.period_for(on)
        before = self
        self.plan = new_plan
        if seats is not None:
            self.seats = seats
        return change_charge(before.period_amount(), self.period_amount(), start, end, on)
