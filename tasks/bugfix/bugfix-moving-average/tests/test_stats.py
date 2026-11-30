import unittest

from stats import moving_average


class MovingAverageTest(unittest.TestCase):
    def test_docstring_example(self):
        self.assertEqual(moving_average([1, 2, 3, 4], 2), [1.5, 2.5, 3.5])

    def test_window_equals_length(self):
        self.assertEqual(moving_average([2, 4, 6], 3), [4.0])

    def test_window_one_returns_each_value(self):
        self.assertEqual(moving_average([5, -1, 3], 1), [5.0, -1.0, 3.0])

    def test_window_larger_than_values(self):
        self.assertEqual(moving_average([1, 2], 3), [])

    def test_empty_values(self):
        self.assertEqual(moving_average([], 1), [])

    def test_zero_and_negative_window_raise(self):
        for window in (0, -1):
            with self.subTest(window=window):
                with self.assertRaises(ValueError):
                    moving_average([1, 2, 3], window)

    def test_floats(self):
        result = moving_average([0.1, 0.2, 0.3, 0.4], 3)
        self.assertEqual(len(result), 2)
        self.assertAlmostEqual(result[0], 0.2)
        self.assertAlmostEqual(result[1], 0.3)

    def test_tuple_input_not_modified(self):
        data = (1, 2, 3, 4, 5)
        self.assertEqual(moving_average(data, 4), [2.5, 3.5])
        self.assertEqual(data, (1, 2, 3, 4, 5))


if __name__ == "__main__":
    unittest.main()
