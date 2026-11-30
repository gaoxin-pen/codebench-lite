import unittest

from shop import Cart, ShopError, UnknownSku

PRICES = {"pen": 150, "book": 1299, "bag": 4000}
COUPONS = {"TEN": ("percent", 10), "FIVE": ("fixed", 500), "HUGE": ("fixed", 100000)}


class LegacyTest(unittest.TestCase):
    def test_subtotal_and_total(self):
        c = Cart(PRICES)
        c.add("pen", 2)
        c.add("book")
        self.assertEqual(c.subtotal(), 1599)
        self.assertEqual(c.total(), 1599)

    def test_unknown_sku_and_bad_qty(self):
        c = Cart(PRICES)
        with self.assertRaises(UnknownSku):
            c.add("nope")
        with self.assertRaises(ValueError):
            c.add("pen", 0)

    def test_remove(self):
        c = Cart(PRICES)
        c.add("pen")
        c.remove("pen")
        self.assertEqual(c.total(), 0)


class CouponTest(unittest.TestCase):
    def make(self):
        c = Cart(PRICES, COUPONS)
        c.add("book")
        c.add("pen", 3)
        return c  # subtotal 1749

    def test_percent_floors(self):
        c = self.make()
        c.apply_coupon("TEN")
        self.assertEqual(c.discount(), 174)
        self.assertEqual(c.total(), 1575)

    def test_fixed(self):
        c = self.make()
        c.apply_coupon("FIVE")
        self.assertEqual(c.discount(), 500)
        self.assertEqual(c.total(), 1249)

    def test_fixed_capped_at_subtotal(self):
        c = self.make()
        c.apply_coupon("HUGE")
        self.assertEqual(c.discount(), 1749)
        self.assertEqual(c.total(), 0)

    def test_unknown_code_keeps_previous(self):
        from shop import InvalidCoupon

        c = self.make()
        c.apply_coupon("FIVE")
        with self.assertRaises(InvalidCoupon) as ctx:
            c.apply_coupon("BOGUS")
        self.assertIsInstance(ctx.exception, ShopError)
        self.assertEqual(c.discount(), 500)

    def test_replace_and_remove(self):
        c = self.make()
        c.apply_coupon("FIVE")
        c.apply_coupon("TEN")
        self.assertEqual(c.discount(), 174)
        c.remove_coupon()
        c.remove_coupon()
        self.assertEqual(c.discount(), 0)
        self.assertEqual(c.total(), 1749)

    def test_discount_follows_cart(self):
        c = Cart(PRICES, COUPONS)
        c.apply_coupon("TEN")
        self.assertEqual(c.discount(), 0)
        c.add("bag")
        self.assertEqual(c.discount(), 400)
        c.remove("bag")
        self.assertEqual(c.total(), 0)

    def test_no_coupons_given(self):
        from shop import InvalidCoupon

        with self.assertRaises(InvalidCoupon):
            Cart(PRICES).apply_coupon("TEN")


if __name__ == "__main__":
    unittest.main()
