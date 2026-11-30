import unittest

from calc import evaluate


class EvaluateTest(unittest.TestCase):
    def test_values(self):
        cases = {
            "1": 1, "007": 7, " 12 * ( 3 +4 ) ": 84, "2+3*4": 14, "(2+3)*4": 20,
            "10-3-2": 5, "100/10/5": 2, "2*3%4": 2, "2^3*2": 16, "2^0": 1, "0^0": 1,
            "-(2+3)*2": -10, "2*-3": -6, "\t4\t+\t5": 9, "((((7))))": 7, "1+2*3^2-4": 15,
        }
        for src, want in cases.items():
            with self.subTest(src=src):
                self.assertEqual(evaluate(src), want)

    def test_power_and_unary(self):
        cases = {
            "2^3^2": 512, "-2^2": -4, "-3^2": -9, "(-3)^2": 9, "--3": 3, "+4": 4,
            "2^+3": 8, "-+-2": 2, "- - 2^2": 4, "2^(1+1)^2": 16,
        }
        for src, want in cases.items():
            with self.subTest(src=src):
                self.assertEqual(evaluate(src), want)

    def test_truncating_division(self):
        cases = {"7/2": 3, "-7/2": -3, "7/-2": -3, "-7/-2": 3, "-7%3": -1, "7%-3": 1, "7%3": 1, "-7%-3": -1, "6/3": 2, "0/5": 0}
        for src, want in cases.items():
            with self.subTest(src=src):
                self.assertEqual(evaluate(src), want)

    def test_big_integers(self):
        self.assertEqual(evaluate("2^100"), 2 ** 100)
        self.assertEqual(evaluate("99999999999*99999999999"), 99999999999 ** 2)

    def test_zero_division(self):
        for src in ["1/0", "5%0", "1/(2-2)", "3+4%(1-1)"]:
            with self.subTest(src=src):
                with self.assertRaises(ZeroDivisionError):
                    evaluate(src)

    def test_negative_exponent(self):
        for src in ["2^-1", "2^(0-3)", "0^-1"]:
            with self.subTest(src=src):
                with self.assertRaises(ValueError):
                    evaluate(src)

    def test_syntax_errors(self):
        bad = ["", "   ", "1+", "+", "(1", "1)", "1 2", "()", "2**3", "1+*2", "a", "1.5", "1_0",
               "(1+2", "1+(2*)", "*3", "2^", "^2", "3 4 + 5", "1,2", "1 = 1", "(1)(2)", "2(3)"]
        for src in bad:
            with self.subTest(src=src):
                with self.assertRaises(ValueError):
                    evaluate(src)

    def test_syntax_checked_before_evaluation(self):
        for src in ["1/0+", "1/0 2", "(1/0", "5%0)"]:
            with self.subTest(src=src):
                with self.assertRaises(ValueError):
                    evaluate(src)

    def test_returns_int(self):
        self.assertIs(type(evaluate("6/3")), int)


if __name__ == "__main__":
    unittest.main()
