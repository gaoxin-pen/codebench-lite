import unittest

from rects import overlap_area, bounding_box, contains


class OverlapTest(unittest.TestCase):
    def test_table(self):
        cases = [
            ((0, 0, 4, 4), (2, 2, 6, 6), 4),
            ((0, 0, 4, 4), (4, 0, 8, 4), 0),
            ((0, 0, 4, 4), (4, 4, 8, 8), 0),
            ((0, 0, 4, 4), (10, 10, 12, 12), 0),
            ((0, 0, 10, 10), (2, 3, 5, 4), 3),
            ((-5, -5, 0, 0), (-3, -9, 7, -2), 9),
            ((0, 0, 3, 3), (0, 0, 3, 3), 9),
            ((0, 0, 1, 100), (0, 50, 100, 51), 1),
        ]
        for a, b, want in cases:
            with self.subTest(a=a, b=b):
                self.assertEqual(overlap_area(a, b), want)
                self.assertEqual(overlap_area(b, a), want)


class BoundingBoxTest(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(bounding_box([(0, 0, 1, 1), (5, -2, 6, 3)]), (0, -2, 6, 3))

    def test_single(self):
        self.assertEqual(bounding_box([(1, 2, 3, 4)]), (1, 2, 3, 4))

    def test_nested_and_negative(self):
        self.assertEqual(bounding_box([(-10, -10, 10, 10), (-1, -1, 1, 1), (-20, 3, -15, 4)]), (-20, -10, 10, 10))

    def test_empty(self):
        with self.assertRaises(ValueError):
            bounding_box([])


class ContainsTest(unittest.TestCase):
    def test_table(self):
        cases = [
            ((0, 0, 10, 10), (2, 2, 5, 5), True),
            ((0, 0, 10, 10), (0, 0, 10, 10), True),
            ((0, 0, 10, 10), (0, 0, 10, 11), False),
            ((0, 0, 10, 10), (-1, 2, 5, 5), False),
            ((0, 0, 10, 10), (5, 5, 11, 6), False),
            ((0, 0, 10, 10), (20, 20, 30, 30), False),
            ((2, 2, 5, 5), (0, 0, 10, 10), False),
        ]
        for outer, inner, want in cases:
            with self.subTest(outer=outer, inner=inner):
                self.assertIs(contains(outer, inner), want)


if __name__ == "__main__":
    unittest.main()
