import unittest
from fractions import Fraction as F

from units import DimensionError, Quantity, UnitsError, evaluate


def ev(text):
    q = evaluate(text)
    return q.value, q.unit


class LegacyTest(unittest.TestCase):
    def test_add_sub_left_unit(self):
        self.assertEqual(ev("5 km + 300 m"), (F(5300, 1000), "km"))
        self.assertEqual(ev("1 h - 30 min"), (F(1, 2), "h"))

    def test_decimal_exact(self):
        self.assertEqual(ev("1.5 m + 0.25 m"), (F(7, 4), "m"))

    def test_dimension_mismatch(self):
        with self.assertRaises(DimensionError):
            evaluate("1 m + 1 kg")

    def test_unknown_unit(self):
        from units import UnknownUnitError

        with self.assertRaises(UnknownUnitError):
            evaluate("1 parsec")

    def test_quantity_to(self):
        self.assertEqual(Quantity(2, "km").to("m").value, 2000)


class NewSyntaxTest(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(ev("2 + 3 * 4"), (14, None))
        self.assertEqual(ev("(2 + 3) * 4"), (20, None))
        self.assertEqual(ev("7 / 2"), (F(7, 2), None))

    def test_precedence_with_units(self):
        self.assertEqual(ev("1 m + 2 m * 3"), (7, "m"))
        self.assertEqual(ev("10 km / 4 + 1 km"), (F(7, 2), "km"))

    def test_scaling_both_sides(self):
        self.assertEqual(ev("2 km * 3"), (6, "km"))
        self.assertEqual(ev("3 * 2 km"), (6, "km"))
        self.assertEqual(ev("2 * (1 m + 50 cm)"), (F(3), "m"))

    def test_ratio(self):
        self.assertEqual(ev("3 km / 500 m"), (6, None))
        self.assertEqual(ev("90 min / 1 h"), (F(3, 2), None))

    def test_dimension_errors(self):
        for text in ("2 m * 3 m", "4 / 2 m", "1 m / 1 kg", "1 m + 2", "2 + 1 m", "1 / 0 + 1 m"):
            with self.assertRaises((DimensionError, ZeroDivisionError)):
                evaluate(text)

    def test_zero_division(self):
        with self.assertRaises(ZeroDivisionError):
            evaluate("5 m / 0")
        with self.assertRaises(ZeroDivisionError):
            evaluate("5 m / (3 - 3)")

    def test_in_conversion(self):
        self.assertEqual(ev("5 km + 300 m in m"), (5300, "m"))
        self.assertEqual(ev("2 * 90 min in h"), (3, "h"))
        self.assertEqual(ev("1 km in cm"), (100000, "cm"))
        self.assertEqual(ev("1 m in km"), (F(1, 1000), "km"))

    def test_in_errors(self):
        from units import UnknownUnitError

        with self.assertRaises(DimensionError):
            evaluate("1 m in kg")
        with self.assertRaises(DimensionError):
            evaluate("4 / 2 in m")
        with self.assertRaises(DimensionError):
            evaluate("3 m / 1 m in m")
        with self.assertRaises(UnknownUnitError):
            evaluate("1 m in furlong")

    def test_parse_errors(self):
        from units import UnitsError

        for text in ("", "1 +", "* 2", "(1 m", "1 m)", "1 m 2 m", "1 m in", "1 m in m m",
                     "5 $ 3", "(1 + 1) m", "1 m in 3", "in m", "1 + + 2"):
            with self.assertRaises(UnitsError, msg=text) as ctx:
                evaluate(text)
            self.assertNotIsInstance(ctx.exception, DimensionError, text)
        from units.errors import ParseError

        with self.assertRaises(ParseError):
            evaluate("1 m in m m")

    def test_plain_number_unit_is_none(self):
        q = evaluate("4")
        self.assertIsNone(q.unit)
        self.assertEqual(q.value, 4)
        self.assertEqual(ev("1.5 * 2"), (3, None))


if __name__ == "__main__":
    unittest.main()
