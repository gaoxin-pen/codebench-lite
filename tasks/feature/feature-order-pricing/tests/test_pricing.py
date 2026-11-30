import unittest

from pricing import Line, price_order, render_receipt
from pricing.money import fmt


class LegacyTest(unittest.TestCase):
    def test_plain_order(self):
        r = price_order([Line("a", 250, 2), Line("b", 99, 1)])
        self.assertEqual(r["subtotal_cents"], 599)
        self.assertEqual(r["total_cents"], 599)
        self.assertEqual([p["total_cents"] for p in r["lines"]], [500, 99])
        self.assertEqual(r["lines"][0]["sku"], "a")

    def test_line_validation(self):
        for args in (("a", -1, 1), ("a", 1, 0), ("a", 1.5, 1), ("a", 1, True)):
            with self.assertRaises(ValueError):
                Line(*args)

    def test_plain_receipt_and_fmt(self):
        r = price_order([Line("a", 250, 2), Line("b", 99, 1)])
        self.assertEqual(render_receipt(r), "a x2 5.00\nb x1 0.99\nTOTAL 5.99")
        self.assertEqual(fmt(5), "0.05")


class DiscountTest(unittest.TestCase):
    TIERS = {"a": [(10, 20), (5, 10), (50, 30)], "z": [(1, 5)]}

    def test_best_tier_selected(self):
        for qty, pct in ((4, 0), (5, 10), (9, 10), (10, 20), (49, 20), (50, 30)):
            r = price_order([Line("a", 100, qty)], tiers=self.TIERS)
            p = r["lines"][0]
            self.assertEqual(p["gross_cents"], 100 * qty)
            self.assertEqual(p["discount_cents"], 100 * qty * pct // 100, (qty, pct))
            self.assertEqual(p["total_cents"], p["gross_cents"] - p["discount_cents"])

    def test_half_up_rounding(self):
        r = price_order([Line("a", 5, 5)], tiers={"a": [(1, 10)]})  # 25 * 10% = 2.5 -> 3
        self.assertEqual(r["lines"][0]["discount_cents"], 3)
        r = price_order([Line("a", 5, 1)], tiers={"a": [(1, 10)]})  # 0.5 -> 1
        self.assertEqual(r["lines"][0]["discount_cents"], 1)
        r = price_order([Line("a", 4, 1)], tiers={"a": [(1, 10)]})  # 0.4 -> 0
        self.assertEqual(r["lines"][0]["discount_cents"], 0)

    def test_other_skus_untouched(self):
        r = price_order([Line("b", 100, 100)], tiers=self.TIERS)
        self.assertEqual(r["lines"][0]["discount_cents"], 0)
        self.assertEqual(r["subtotal_cents"], 10000)

    def test_invalid_tiers(self):
        line = [Line("a", 1, 1)]
        for bad in ({"q": [(0, 10)]}, {"q": [(1, 0)]}, {"q": [(1, 101)]}, {"q": [(1, 5.0)]},
                    {"q": [(2, 5), (2, 6)]}, {"q": [(True, 5)]}):
            with self.assertRaises(ValueError):
                price_order(line, tiers=bad)


class TaxTest(unittest.TestCase):
    def test_tax_per_line_rounded(self):
        # 8.25% on 10 -> 0.825 -> 1 ; on 10 again -> 1 ; summed per line = 2 (not 21*.0825=1.7 -> 2)
        r = price_order([Line("a", 10, 1), Line("b", 10, 1), Line("c", 10, 1)], tax_bps=825)
        self.assertEqual([p["tax_cents"] for p in r["lines"]], [1, 1, 1])
        self.assertEqual(r["tax_cents"], 3)
        self.assertEqual(r["subtotal_cents"], 30)
        self.assertEqual(r["total_cents"], 33)

    def test_tax_on_net_after_discount(self):
        r = price_order([Line("a", 1000, 10)], tiers={"a": [(10, 10)]}, tax_bps=2000)
        p = r["lines"][0]
        self.assertEqual((p["gross_cents"], p["discount_cents"], p["total_cents"]),
                         (10000, 1000, 9000))
        self.assertEqual(p["tax_cents"], 1800)
        self.assertEqual(r["total_cents"], 10800)

    def test_default_has_zero_tax(self):
        r = price_order([Line("a", 10, 1)])
        self.assertEqual(r["tax_cents"], 0)
        self.assertEqual(r["lines"][0]["tax_cents"], 0)

    def test_invalid_tax(self):
        for bad in (-1, 1.5, True, "10"):
            with self.assertRaises(ValueError):
                price_order([Line("a", 10, 1)], tax_bps=bad)

    def test_receipt_with_discount_and_tax(self):
        r = price_order([Line("a", 1000, 10), Line("b", 50, 1)], tiers={"a": [(10, 10)]},
                        tax_bps=1000)
        self.assertEqual(render_receipt(r),
                         "a x10 90.00 (-10.00)\nb x1 0.50\nSUBTOTAL 90.50\nTAX 9.05\nTOTAL 99.55")

    def test_receipt_discount_without_tax(self):
        r = price_order([Line("a", 100, 5)], tiers={"a": [(5, 10)]})
        self.assertEqual(render_receipt(r), "a x5 4.50 (-0.50)\nTOTAL 4.50")

    def test_fmt_negative(self):
        self.assertEqual(fmt(-5), "-0.05")
        self.assertEqual(fmt(-1234), "-12.34")


if __name__ == "__main__":
    unittest.main()
