import random
import unittest

from perimeter import union_area, union_perimeter


def brute(rects):
    cells = set()
    for x1, y1, x2, y2 in rects:
        for x in range(x1, x2):
            for y in range(y1, y2):
                cells.add((x, y))
    per = 0
    for x, y in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in cells:
                per += 1
    return len(cells), per


class UnionTest(unittest.TestCase):
    def check(self, rects, area, per):
        self.assertEqual(union_area(rects), area)
        self.assertEqual(union_perimeter(rects), per)

    def test_empty(self):
        self.check([], 0, 0)

    def test_single(self):
        self.check([(0, 0, 2, 3)], 6, 10)
        self.check([(-5, -5, -4, -4)], 1, 4)

    def test_touching_edge(self):
        self.check([(0, 0, 2, 2), (2, 0, 4, 2)], 8, 12)
        self.check([(0, 0, 2, 2), (0, 2, 2, 5)], 10, 14)

    def test_partial_shared_edge(self):
        self.check([(0, 0, 2, 2), (2, 1, 4, 4)], 10, 16)

    def test_l_shape_overlap(self):
        self.check([(0, 0, 4, 2), (0, 0, 2, 4)], 12, 16)

    def test_ring_with_hole(self):
        self.check([(0, 0, 3, 1), (0, 2, 3, 3), (0, 1, 1, 2), (2, 1, 3, 2)], 8, 16)

    def test_duplicates_and_nested(self):
        self.check([(0, 0, 5, 5), (0, 0, 5, 5), (1, 1, 2, 2)], 25, 20)

    def test_disjoint_and_corner_touch(self):
        self.check([(0, 0, 1, 1), (5, 5, 6, 6)], 2, 8)
        self.check([(0, 0, 1, 1), (1, 1, 2, 2)], 2, 8)

    def test_plus_shape(self):
        self.check([(1, 0, 2, 3), (0, 1, 3, 2)], 5, 12)

    def test_large_coordinates(self):
        big = 10 ** 9
        self.check([(0, 0, big, big)], big * big, 4 * big)
        self.check([(0, 0, big, 1), (0, 0, 1, big)], 2 * big - 1, 4 * big)

    def test_invalid(self):
        for bad in [(1, 1, 1, 2), (3, 0, 1, 2), (0, 5, 4, 5), (0, 5, 4, 2)]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    union_area([(0, 0, 1, 1), bad])
                with self.assertRaises(ValueError):
                    union_perimeter([(0, 0, 1, 1), bad])

    def test_random_against_unit_cells(self):
        rng = random.Random(20240607)
        for trial in range(250):
            rects = []
            for _ in range(rng.randint(1, 7)):
                x1 = rng.randint(0, 8)
                y1 = rng.randint(0, 8)
                rects.append((x1, y1, x1 + rng.randint(1, 5), y1 + rng.randint(1, 5)))
            area, per = brute(rects)
            with self.subTest(trial=trial, rects=rects):
                self.assertEqual(union_area(rects), area)
                self.assertEqual(union_perimeter(rects), per)


if __name__ == "__main__":
    unittest.main()
