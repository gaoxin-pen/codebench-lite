import unittest

from slots import common_free


class CommonFreeTest(unittest.TestCase):
    def test_no_busy(self):
        self.assertEqual(common_free([], 540, 1020, 30), [(540, 1020)])
        self.assertEqual(common_free([[], []], 540, 1020, 30), [(540, 1020)])

    def test_example(self):
        self.assertEqual(common_free([[(540, 600)], [(570, 650)]], 540, 780, 30), [(650, 780)])

    def test_two_people(self):
        busy = [[(540, 600), (720, 780)], [(570, 650)]]
        self.assertEqual(common_free(busy, 540, 1020, 30), [(650, 720), (780, 1020)])
        self.assertEqual(common_free(busy, 540, 1020, 80), [(780, 1020)])

    def test_min_len_boundary_inclusive(self):
        self.assertEqual(common_free([[(0, 10), (40, 50)]], 0, 50, 30), [(10, 40)])
        self.assertEqual(common_free([[(0, 10), (40, 50)]], 0, 50, 31), [])

    def test_touching_busy_leave_no_gap(self):
        self.assertEqual(common_free([[(600, 660)], [(660, 720)]], 540, 780, 1), [(540, 600), (720, 780)])
        self.assertEqual(common_free([[(600, 660), (660, 720)]], 540, 780, 1), [(540, 600), (720, 780)])

    def test_clipping_to_day(self):
        self.assertEqual(common_free([[(0, 500), (1100, 1200)]], 540, 1020, 10), [(540, 1020)])
        self.assertEqual(common_free([[(0, 560)]], 540, 600, 10), [(560, 600)])
        self.assertEqual(common_free([[(0, 2000)]], 540, 600, 1), [])

    def test_unsorted_overlapping_duplicates(self):
        busy = [[(700, 800), (100, 300), (250, 400), (100, 300)], [(390, 410), (790, 900)]]
        self.assertEqual(common_free(busy, 0, 1000, 50), [(0, 100), (410, 700), (900, 1000)])

    def test_zero_length_busy_ignored(self):
        self.assertEqual(common_free([[(600, 600)]], 540, 780, 30), [(540, 780)])

    def test_bad_day(self):
        self.assertEqual(common_free([[(1, 2)]], 100, 100, 1), [])
        self.assertEqual(common_free([], 200, 100, 1), [])

    def test_fully_busy(self):
        self.assertEqual(common_free([[(0, 50)], [(50, 100)]], 0, 100, 1), [])

    def test_errors(self):
        with self.assertRaises(ValueError):
            common_free([[(10, 5)]], 0, 100, 5)
        with self.assertRaises(ValueError):
            common_free([[(1, 5)]], 0, 100, 0)

    def test_input_not_modified(self):
        busy = [[(30, 40), (0, 10)]]
        common_free(busy, 0, 50, 1)
        self.assertEqual(busy, [[(30, 40), (0, 10)]])


if __name__ == "__main__":
    unittest.main()
