import unittest

from wrap import wrap_text


class WrapTest(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(wrap_text("the quick brown fox", 9), ["the quick", "brown fox"])

    def test_exact_fit_boundary(self):
        self.assertEqual(wrap_text("aa bb cc", 5), ["aa bb", "cc"])
        self.assertEqual(wrap_text("aa bb cc", 4), ["aa", "bb", "cc"])
        self.assertEqual(wrap_text("aa bb cc", 8), ["aa bb cc"])

    def test_whitespace_normalised(self):
        self.assertEqual(wrap_text("  a \n\n b\t\tc  ", 10), ["a b c"])

    def test_long_word_alone(self):
        self.assertEqual(wrap_text("hi extraordinarily ok", 6), ["hi", "extraordinarily", "ok"])
        self.assertEqual(wrap_text("ab verylongword cd ef", 5), ["ab", "verylongword", "cd ef"])

    def test_long_word_first_and_last(self):
        self.assertEqual(wrap_text("abcdefgh x", 3), ["abcdefgh", "x"])
        self.assertEqual(wrap_text("x abcdefgh", 3), ["x", "abcdefgh"])

    def test_no_words(self):
        self.assertEqual(wrap_text("", 5), [])
        self.assertEqual(wrap_text("   \n\t ", 5), [])

    def test_width_one(self):
        self.assertEqual(wrap_text("a b cd", 1), ["a", "b", "cd"])

    def test_greedy_not_balanced(self):
        self.assertEqual(wrap_text("a bb ccc dddd", 6), ["a bb", "ccc", "dddd"])

    def test_bad_width(self):
        for w in (0, -3):
            with self.subTest(w=w):
                with self.assertRaises(ValueError):
                    wrap_text("a", w)


if __name__ == "__main__":
    unittest.main()
