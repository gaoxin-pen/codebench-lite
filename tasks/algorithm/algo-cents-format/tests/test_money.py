import unittest

from money import format_cents, split_evenly


class FormatTest(unittest.TestCase):
    def test_table(self):
        cases = {
            0: "$0.00", 5: "$0.05", 99: "$0.99", 100: "$1.00", 123456: "$1,234.56",
            100000: "$1,000.00", 99999: "$999.99", 123456789012: "$1,234,567,890.12",
        }
        for cents, want in cases.items():
            with self.subTest(cents=cents):
                self.assertEqual(format_cents(cents), want)

    def test_negative(self):
        for cents, want in {-1: "-$0.01", -507: "-$5.07", -100000: "-$1,000.00", -12345678: "-$123,456.78"}.items():
            with self.subTest(cents=cents):
                self.assertEqual(format_cents(cents), want)


class SplitTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(split_evenly(100, 3), [34, 33, 33])
        self.assertEqual(split_evenly(10, 4), [3, 3, 2, 2])
        self.assertEqual(split_evenly(9, 3), [3, 3, 3])

    def test_fewer_cents_than_parts(self):
        self.assertEqual(split_evenly(2, 5), [1, 1, 0, 0, 0])
        self.assertEqual(split_evenly(0, 3), [0, 0, 0])

    def test_single_part(self):
        self.assertEqual(split_evenly(777, 1), [777])

    def test_sum_and_spread(self):
        for total in range(0, 60, 7):
            for parts in range(1, 9):
                with self.subTest(total=total, parts=parts):
                    got = split_evenly(total, parts)
                    self.assertEqual(len(got), parts)
                    self.assertEqual(sum(got), total)
                    self.assertEqual(got, sorted(got, reverse=True))
                    self.assertLessEqual(max(got) - min(got), 1)

    def test_errors(self):
        with self.assertRaises(ValueError):
            split_evenly(10, 0)
        with self.assertRaises(ValueError):
            split_evenly(10, -2)
        with self.assertRaises(ValueError):
            split_evenly(-1, 3)


if __name__ == "__main__":
    unittest.main()
