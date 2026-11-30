import unittest

from allocate import allocate, split_evenly


class AllocateTest(unittest.TestCase):
    def test_ties_go_to_lower_index(self):
        self.assertEqual(allocate(100, [1, 1, 1]), [34, 33, 33])
        self.assertEqual(allocate(5, [1, 1]), [3, 2])
        self.assertEqual(allocate(2, [1, 1, 1, 1]), [1, 1, 0, 0])

    def test_largest_remainder_first(self):
        # exact shares 1.66.., 3.33.., 5.0 -> floors 1, 3, 5; the extra cent
        # goes to the largest remainder (index 0, remainder 4/6)
        self.assertEqual(allocate(10, [1, 2, 3]), [2, 3, 5])
        # exact shares 3.5, 3.5, 3.0 ... remainders tie at 1/2 -> index 0,1
        self.assertEqual(allocate(10, [7, 7, 6]), [4, 3, 3])

    def test_remainder_beats_index(self):
        # weights 1,3: shares of 6 -> 1.5, 4.5 ; floors 1,4 ; tie -> index 0
        self.assertEqual(allocate(6, [1, 3]), [2, 4])
        # weights 3,1,3 of 10 -> 4.28, 1.42, 4.28 ; floors 4,1,4 ; remainders
        # 2/7, 3/7, 2/7 -> index 1 gets the cent... then index 0
        self.assertEqual(allocate(10, [3, 1, 3]), [4, 2, 4])

    def test_sum_is_total(self):
        for total in (0, 1, 7, 99, 1000, 12345):
            for weights in ([1], [1, 2], [5, 3, 2], [1, 1, 1, 1, 1, 1, 1], [0, 4, 9]):
                with self.subTest(total=total, weights=weights):
                    self.assertEqual(sum(allocate(total, weights)), total)

    def test_negative_total_mirrors_positive(self):
        self.assertEqual(allocate(-100, [1, 1, 1]), [-34, -33, -33])
        self.assertEqual(allocate(-10, [1, 2, 3]), [-2, -3, -5])
        self.assertEqual(allocate(-7, [1, 1]), [-4, -3])

    def test_zero_weights_allowed(self):
        self.assertEqual(allocate(3, [0, 1, 1]), [0, 2, 1])
        self.assertEqual(allocate(100, [0, 5, 0]), [0, 100, 0])

    def test_zero_total(self):
        self.assertEqual(allocate(0, [1, 2]), [0, 0])

    def test_invalid_weights(self):
        for weights in ([], [0, 0], [1, -1]):
            with self.subTest(weights=weights):
                with self.assertRaises(ValueError):
                    allocate(10, weights)

    def test_weights_not_modified(self):
        w = [3, 1, 2]
        allocate(10, w)
        self.assertEqual(w, [3, 1, 2])

    def test_split_evenly(self):
        self.assertEqual(split_evenly(100, 3), [34, 33, 33])
        self.assertEqual(split_evenly(-5, 2), [-3, -2])
        with self.assertRaises(ValueError):
            split_evenly(10, 0)


if __name__ == "__main__":
    unittest.main()
