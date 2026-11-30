import unittest

from wrap import indent_block, wrap


class WrapTest(unittest.TestCase):
    def test_exact_fit(self):
        self.assertEqual(wrap("aaa bbb ccc", 7), ["aaa bbb", "ccc"])

    def test_line_of_exactly_width(self):
        self.assertEqual(wrap("ab cd", 5), ["ab cd"])

    def test_one_less_than_needed(self):
        self.assertEqual(wrap("ab cd", 4), ["ab", "cd"])

    def test_long_paragraph(self):
        text = "the quick brown fox jumps over the lazy dog"
        self.assertEqual(
            wrap(text, 15),
            ["the quick brown", "fox jumps over", "the lazy dog"],
        )

    def test_long_word_alone(self):
        self.assertEqual(wrap("a extraordinarily b", 6), ["a", "extraordinarily", "b"])

    def test_whitespace_normalised(self):
        self.assertEqual(wrap("  a\t b\n\nc  ", 10), ["a b c"])

    def test_empty_inputs(self):
        self.assertEqual(wrap("", 10), [])
        self.assertEqual(wrap("   \n ", 10), [])

    def test_bad_width(self):
        with self.assertRaises(ValueError):
            wrap("x", 0)

    def test_lines_never_exceed_width(self):
        for line in wrap("lorem ipsum dolor sit amet consectetur", 12):
            self.assertLessEqual(len(line), 12)

    def test_indent_block(self):
        self.assertEqual(indent_block(["a", "", "b"], "> "), ["> a", "", "> b"])


if __name__ == "__main__":
    unittest.main()
