import unittest
from datetime import date

from billing.dates import add_months, days_in_month, is_leap, months_between
from billing.invoice import Line, build_invoice
from billing.money import format_cents, mul_div_round, parse_cents, percent_of, split_cents
from billing.plans import PLANS
from billing.proration import change_charge
from billing.subscription import Subscription


class DatesTest(unittest.TestCase):
    def test_century_leap_years(self):
        self.assertTrue(is_leap(2000))
        self.assertTrue(is_leap(2400))
        self.assertFalse(is_leap(1900))
        self.assertFalse(is_leap(2100))
        self.assertTrue(is_leap(2024))
        self.assertFalse(is_leap(2023))

    def test_days_in_february(self):
        self.assertEqual(days_in_month(2000, 2), 29)
        self.assertEqual(days_in_month(2100, 2), 28)

    def test_add_months_clamps(self):
        self.assertEqual(add_months(date(2023, 1, 31), 1), date(2023, 2, 28))
        self.assertEqual(add_months(date(2024, 1, 31), 1), date(2024, 2, 29))
        self.assertEqual(add_months(date(2024, 12, 15), 1), date(2025, 1, 15))
        self.assertEqual(add_months(date(2024, 3, 31), -1), date(2024, 2, 29))
        self.assertEqual(add_months(date(2000, 1, 31), 1), date(2000, 2, 29))


class MonthsBetweenTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(months_between(date(2024, 1, 31), date(2024, 2, 29)), 1)
        self.assertEqual(months_between(date(2023, 1, 31), date(2023, 2, 28)), 1)
        self.assertEqual(months_between(date(2024, 1, 31), date(2024, 2, 27)), 0)
        self.assertEqual(months_between(date(2024, 1, 15), date(2025, 3, 14)), 13)
        self.assertEqual(months_between(date(2024, 1, 15), date(2025, 3, 15)), 14)
        self.assertEqual(months_between(date(2024, 5, 5), date(2024, 5, 5)), 0)

    def test_matches_definition(self):
        a = date(2023, 12, 31)
        for offset in range(0, 800, 17):
            b = date.fromordinal(a.toordinal() + offset)
            k = months_between(a, b)
            self.assertLessEqual(add_months(a, k), b)
            self.assertGreater(add_months(a, k + 1), b)
        with self.assertRaises(ValueError):
            months_between(date(2024, 2, 1), date(2024, 1, 31))


class FormatParseTest(unittest.TestCase):
    def test_format_cents(self):
        self.assertEqual(format_cents(123456), "$1,234.56")
        self.assertEqual(format_cents(0), "$0.00")
        self.assertEqual(format_cents(5), "$0.05")
        self.assertEqual(format_cents(-5), "-$0.05")
        self.assertEqual(format_cents(-100), "-$1.00")
        self.assertEqual(format_cents(-123456), "-$1,234.56")
        self.assertEqual(format_cents(100000000), "$1,000,000.00")

    def test_parse_cents(self):
        self.assertEqual(parse_cents("12"), 1200)
        self.assertEqual(parse_cents("12.5"), 1250)
        self.assertEqual(parse_cents("12.05"), 1205)
        self.assertEqual(parse_cents(".5"), 50)
        self.assertEqual(parse_cents("-0.05"), -5)
        self.assertEqual(parse_cents("+7.10"), 710)
        self.assertEqual(parse_cents("  3.00 "), 300)
        self.assertEqual(parse_cents("0"), 0)

    def test_parse_rejects_garbage(self):
        for bad in ["", " ", "1.", "1.234", "1e3", "--1", "abc", "-", ".", "1.2.3", "$5"]:
            with self.assertRaises(ValueError, msg=bad):
                parse_cents(bad)

    def test_roundtrip(self):
        for cents in (0, 1, 9, 10, 99, 100, 101, 99999, -1, -10, -250):
            text = format_cents(cents).replace("$", "").replace(",", "")
            self.assertEqual(parse_cents(text), cents)


class MoneyTest(unittest.TestCase):
    def test_half_up(self):
        self.assertEqual(mul_div_round(5, 1, 2), 3)
        self.assertEqual(mul_div_round(1, 1, 2), 1)
        self.assertEqual(mul_div_round(3, 1, 2), 2)
        self.assertEqual(mul_div_round(7, 1, 3), 2)
        self.assertEqual(mul_div_round(0, 5, 7), 0)

    def test_percent_of(self):
        self.assertEqual(percent_of(1000, 25), 3)
        self.assertEqual(percent_of(1000, 1000), 100)
        self.assertEqual(percent_of(999, 1000), 100)
        self.assertEqual(percent_of(1050, 100), 11)

    def test_large_amounts_are_exact(self):
        big = 10 ** 17 + 1
        self.assertEqual(mul_div_round(big, 1, 1), big)
        self.assertEqual(mul_div_round(big, 3, 3), big)
        self.assertEqual(mul_div_round(10 ** 16 + 5, 1, 10), 10 ** 15 + 1)

    def test_split_largest_remainder(self):
        self.assertEqual(split_cents(10, [5, 5, 1]), [5, 4, 1])
        self.assertEqual(split_cents(100, [1, 1, 1]), [34, 33, 33])
        self.assertEqual(split_cents(10, [1, 5, 5]), [1, 5, 4])
        self.assertEqual(split_cents(5, [3, 3, 3, 1]), [2, 2, 1, 0])

    def test_split_invariants(self):
        for total in (0, 1, 7, 99, 1001):
            for w in ([1], [2, 3], [1, 1, 1, 1], [0, 4, 9], [10, 0, 0, 1]):
                parts = split_cents(total, w)
                self.assertEqual(sum(parts), total)
                self.assertEqual(len(parts), len(w))
                for p, wi in zip(parts, w):
                    if wi == 0:
                        self.assertEqual(p, 0)
        with self.assertRaises(ValueError):
            split_cents(5, [0, 0])


class SubscriptionTest(unittest.TestCase):
    def test_renewals_return_to_anchor_day(self):
        sub = Subscription(PLANS["basic"], date(2024, 1, 31))
        self.assertEqual(
            sub.renewal_dates(4),
            [date(2024, 2, 29), date(2024, 3, 31), date(2024, 4, 30), date(2024, 5, 31)],
        )

    def test_annual_renewals(self):
        sub = Subscription(PLANS["pro-annual"], date(2024, 2, 29))
        self.assertEqual(sub.renewal_dates(3), [date(2025, 2, 28), date(2026, 2, 28), date(2027, 2, 28)])
        sub = Subscription(PLANS["pro-annual"], date(2020, 2, 29))
        self.assertEqual(sub.renewal_dates(5)[-1], date(2025, 2, 28))
        self.assertEqual(sub.renewal_dates(5)[3], date(2024, 2, 29))

    def test_renewals_agree_with_period_for(self):
        sub = Subscription(PLANS["basic"], date(2023, 8, 31))
        dates = sub.renewal_dates(8)
        for first, second in zip([sub.start] + dates, dates):
            self.assertEqual(sub.period_for(first), (first, second))
            self.assertEqual(sub.period_for(second - (second - first) // 2)[0], first)
        self.assertEqual(sub.renewal_dates(0), [])

    def test_period_for_edges(self):
        sub = Subscription(PLANS["basic"], date(2024, 1, 31))
        self.assertEqual(sub.period_for(date(2024, 3, 30)), (date(2024, 2, 29), date(2024, 3, 31)))
        self.assertEqual(sub.period_for(date(2024, 3, 31)), (date(2024, 3, 31), date(2024, 4, 30)))
        with self.assertRaises(ValueError):
            sub.period_for(date(2024, 1, 30))


class ProrationTest(unittest.TestCase):
    def test_leap_february_period(self):
        start, end = date(2000, 2, 1), date(2000, 3, 1)
        # 29 days; 15 remaining from the 15th
        self.assertEqual(change_charge(0, 2900, start, end, date(2000, 2, 15)), 1500)

    def test_non_leap_century_period(self):
        start, end = date(2100, 2, 1), date(2100, 3, 1)
        self.assertEqual(change_charge(0, 2800, start, end, date(2100, 2, 15)), 1400)

    def test_upgrade_rounds_each_side_half_up(self):
        start, end = date(2023, 2, 1), date(2023, 3, 1)  # 28 days, 14 remaining
        # new: 2500 * 14/28 = 1250 ; old: 1001 * 14/28 = 500.5 -> 501
        self.assertEqual(change_charge(1001, 2500, start, end, date(2023, 2, 15)), 1250 - 501)

    def test_change_on_first_day_and_bounds(self):
        start, end = date(2024, 1, 1), date(2024, 2, 1)
        self.assertEqual(change_charge(1000, 2500, start, end, start), 1500)
        self.assertEqual(change_charge(1000, 2500, start, end, date(2024, 1, 31)), 
                         mul_div_round(2500, 1, 31) - mul_div_round(1000, 1, 31))
        with self.assertRaises(ValueError):
            change_charge(1000, 2500, start, end, end)


class ChangePlanTest(unittest.TestCase):
    def test_upgrade_mid_period(self):
        sub = Subscription(PLANS["basic"], date(2024, 2, 1), seats=3)
        self.assertEqual(sub.change_plan(PLANS["pro"], date(2024, 2, 15)), 2327)
        self.assertEqual(sub.plan.name, "pro")
        self.assertEqual(sub.seats, 3)
        self.assertEqual(sub.period_amount(), 7500)

    def test_downgrade_with_new_seats(self):
        sub = Subscription(PLANS["pro"], date(2024, 1, 31), seats=2)
        self.assertEqual(sub.change_plan(PLANS["basic"], date(2024, 3, 10), seats=3), -1355)
        self.assertEqual((sub.plan.name, sub.seats), ("basic", 3))

    def test_change_on_period_start_and_seats_only(self):
        sub = Subscription(PLANS["pro"], date(2024, 1, 31), seats=2)
        self.assertEqual(sub.change_plan(PLANS["basic"], date(2024, 3, 31), seats=3), -2000)
        sub = Subscription(PLANS["basic"], date(2023, 1, 1), seats=1)
        self.assertEqual(sub.change_plan(PLANS["basic"], date(2023, 1, 16), seats=3), 1032)

    def test_interval_mismatch_and_before_start(self):
        sub = Subscription(PLANS["basic"], date(2024, 1, 1))
        with self.assertRaises(ValueError):
            sub.change_plan(PLANS["pro-annual"], date(2024, 1, 5))
        self.assertEqual(sub.plan.name, "basic")
        with self.assertRaises(ValueError):
            sub.change_plan(PLANS["pro"], date(2023, 12, 31))
        self.assertEqual(sub.plan.name, "basic")


class InvoiceTest(unittest.TestCase):
    def test_percent_discount_half_up_and_split(self):
        lines = [Line("a", 500), Line("b", 500), Line("c", 100)]
        inv = build_invoice(lines, discount_bps=1000)  # 10% of 1100 = 110
        self.assertEqual(inv["discount"], 110)
        self.assertEqual(sum(inv["net_lines"]), 990)
        self.assertEqual(inv["net_lines"], [500 - 50, 500 - 50, 100 - 10])

    def test_leftover_goes_to_largest_remainder(self):
        lines = [Line("a", 5), Line("b", 5), Line("c", 1)]
        inv = build_invoice(lines, fixed_discount_cents=10)
        self.assertEqual(inv["net_lines"], [0, 1, 0])
        self.assertEqual(inv["total"], 1)

    def test_credit_lines_not_discounted(self):
        lines = [Line("plan", 2000), Line("credit", -500)]
        inv = build_invoice(lines, discount_bps=2500, tax_bps=1000)
        self.assertEqual(inv["subtotal"], 1500)
        self.assertEqual(inv["discount"], 500)
        self.assertEqual(inv["net_lines"], [1500, -500])
        self.assertEqual(inv["tax"], 100)
        self.assertEqual(inv["total"], 1100)

    def test_tax_half_up_on_net_total(self):
        inv = build_invoice([Line("x", 1000)], tax_bps=25)
        self.assertEqual(inv["tax"], 3)
        self.assertEqual(inv["total"], 1003)

    def test_fixed_discount_capped(self):
        inv = build_invoice([Line("x", 300), Line("y", 200)], discount_bps=5000, fixed_discount_cents=900)
        self.assertEqual(inv["discount"], 500)
        self.assertEqual(inv["net_lines"], [0, 0])
        self.assertEqual(inv["total"], 0)

    def test_only_credits(self):
        inv = build_invoice([Line("credit", -300)], discount_bps=1000, tax_bps=1000)
        self.assertEqual(inv["discount"], 0)
        self.assertEqual(inv["tax"], 0)
        self.assertEqual(inv["total"], -300)


if __name__ == "__main__":
    unittest.main()
