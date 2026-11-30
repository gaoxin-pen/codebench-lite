import unittest

from topwords import top_words


class TopWordsTest(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(top_words("a b a c b a", 2), [("a", 3), ("b", 2)])

    def test_case_folding(self):
        self.assertEqual(top_words("Go go GO gO stop", 1), [("go", 4)])

    def test_tie_break_alphabetical(self):
        self.assertEqual(top_words("pear apple fig apple pear fig kiwi", 4),
                         [("apple", 2), ("fig", 2), ("pear", 2), ("kiwi", 1)])

    def test_punctuation_and_apostrophes(self):
        self.assertEqual(top_words("don't stop, don't! stop-stop.", 3), [("stop", 3), ("don", 2), ("t", 2)])

    def test_digits_are_word_chars(self):
        self.assertEqual(top_words("x1 x1 2 2 2 x", 3), [("2", 3), ("x1", 2), ("x", 1)])

    def test_stopwords(self):
        self.assertEqual(top_words("The cat and THE dog and the bird", 2, stopwords=["the", "And"]),
                         [("bird", 1), ("cat", 1)])
        self.assertEqual(top_words("the the cat", 5, stopwords=iter(["THE"])), [("cat", 1)])

    def test_k_larger_than_distinct(self):
        self.assertEqual(top_words("b a", 10), [("a", 1), ("b", 1)])

    def test_k_zero_and_empty(self):
        self.assertEqual(top_words("a a b", 0), [])
        self.assertEqual(top_words("", 3), [])
        self.assertEqual(top_words("!!! ... ---", 3), [])

    def test_non_ascii_is_separator(self):
        self.assertEqual(top_words("café café", 3), [("caf", 2)])

    def test_negative_k(self):
        with self.assertRaises(ValueError):
            top_words("a", -1)


if __name__ == "__main__":
    unittest.main()
