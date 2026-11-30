import unittest

from csvlite import parse_line
from report import parse_amount, summarize


class ParseLineTest(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(parse_line("a,b,c"), ["a", "b", "c"])
        self.assertEqual(parse_line(" a , b"), [" a ", " b"])

    def test_quoted_comma(self):
        self.assertEqual(parse_line('"Office, supplies",12.5'), ["Office, supplies", "12.5"])

    def test_escaped_quote(self):
        self.assertEqual(parse_line('x,"say ""hi""",y'), ["x", 'say "hi"', "y"])
        self.assertEqual(parse_line('""""'), ['"'])

    def test_empty_fields(self):
        self.assertEqual(parse_line("a,b,"), ["a", "b", ""])
        self.assertEqual(parse_line(",a"), ["", "a"])
        self.assertEqual(parse_line("a,,b"), ["a", "", "b"])
        self.assertEqual(parse_line(""), [""])
        self.assertEqual(parse_line('a,""'), ["a", ""])


class ParseAmountTest(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(parse_amount("0.29"), 29)
        self.assertEqual(parse_amount("4.35"), 435)
        self.assertEqual(parse_amount("12.5"), 1250)
        self.assertEqual(parse_amount("3"), 300)
        self.assertEqual(parse_amount("-1.25"), -125)
        self.assertEqual(parse_amount("0.07"), 7)
        self.assertEqual(parse_amount(" 2.10 "), 210)

    def test_invalid(self):
        for text in ("1.234", "abc", "", "1.2.3", "nan"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_amount(text)


class SummarizeTest(unittest.TestCase):
    def test_totals_and_order(self):
        text = (
            "date,category,amount\n"
            "1,food,10.00\n"
            "2,rent,500\n"
            "3,food,4.35\n"
            "4,fun,0.29\n"
        )
        self.assertEqual(
            summarize(text),
            [("rent", 50000, 1), ("food", 1435, 2), ("fun", 29, 1)],
        )

    def test_tie_sorted_by_name(self):
        text = "category,amount\nzeta,5\nalpha,5\nmid,5\nbig,9\n"
        self.assertEqual(
            [r[0] for r in summarize(text)], ["big", "alpha", "mid", "zeta"]
        )

    def test_quoted_category(self):
        text = 'category,amount\n"Office, supplies",12.5\n"Office, supplies",0.5\n'
        self.assertEqual(summarize(text), [("Office, supplies", 1300, 2)])

    def test_trailing_empty_column(self):
        text = "category,amount,note\nfood,3.5,\nfood,1.5,\"a \"\"b\"\"\"\n"
        self.assertEqual(summarize(text), [("food", 500, 2)])

    def test_blank_lines_skipped(self):
        text = "category,amount\n\nfood,1\n   \nfood,2\n\n"
        self.assertEqual(summarize(text), [("food", 300, 2)])

    def test_column_order_free(self):
        text = "amount,x,category\n2.5,q,a\n"
        self.assertEqual(summarize(text), [("a", 250, 1)])

    def test_wrong_field_count_mentions_line(self):
        text = "category,amount\nfood,1\nbad\n"
        with self.assertRaises(ValueError) as ctx:
            summarize(text)
        self.assertIn("3", str(ctx.exception))

    def test_bad_amount_propagates(self):
        with self.assertRaises(ValueError):
            summarize("category,amount\nfood,1.234\n")


if __name__ == "__main__":
    unittest.main()
