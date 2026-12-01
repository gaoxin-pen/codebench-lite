"""Plan catalogue."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    name: str
    seat_price_cents: int
    interval_months: int = 1


PLANS = {
    "basic": Plan("basic", 1000, 1),
    "pro": Plan("pro", 2500, 1),
    "pro-annual": Plan("pro-annual", 25000, 12),
}
