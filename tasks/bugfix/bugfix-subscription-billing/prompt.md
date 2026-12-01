Support and finance tickets about our subscription billing library (`billing/`). All money is integer cents, dates are plain `datetime.date`. The documented rules are in the docstrings; several tickets have more than one cause.

1. Renewal dates: `Subscription(PLANS["basic"], date(2000, 1, 31)).renewal_dates(2)` returns `[2000-02-28, 2000-03-28]`; it should be `[2000-02-29, 2000-03-31]` (a subscription anchored on the 31st is billed on the 31st whenever the month has one). The same drift shows for `date(2024, 1, 31)` (2024-02-29, 2024-03-29, 2024-04-29 instead of 03-31 and 04-30). `period_for` already gives correct period boundaries.
2. `months_between(date(2024, 1, 31), date(2024, 2, 29))` returns 0; it should be 1.
3. Half cents: `percent_of(1000, 25)` (2.5 cents) returns 2, `percent_of(1050, 100)` (10.5 cents) returns 10 and `mul_div_round(5, 1, 2)` returns 2; all three should round up. Large amounts are affected too: `mul_div_round(10**16 + 5, 1, 10)` returns 1000000000000000, expected 1000000000000001.
4. Discount shares: `split_cents(10, [5, 5, 1])` returns `[5, 5, 0]`. Invoice example: lines of 5, 5 and 1 cents with a fixed discount of 10 give `net_lines == [0, 0, 1]`, expected `[0, 1, 0]`.
5. `Subscription(PLANS["basic"], date(2024, 2, 1), seats=3).change_plan(PLANS["pro"], date(2024, 2, 15))` returns 0; expected 2327 (15 of 29 days remain: the new plan's 7500 share minus the credit for the old 3000, each rounded separately). Afterwards the subscription must be on `pro` with 3 seats.
6. Money formatting: `format_cents(-5)` returns `-$-1.95` and `format_cents(-123456)` returns `-$-1,235.44`; expected `-$0.05` and `-$1,234.56`.
7. Money parsing: `parse_cents("12.5")` returns 1205 and `parse_cents(".5")` returns 5; expected 1250 and 50.

Fix the library. Behaviour that already works (`add_months` clamping, `period_for`, `invoice.py`, `proration.py`, the rejection of malformed money strings) must keep working.
