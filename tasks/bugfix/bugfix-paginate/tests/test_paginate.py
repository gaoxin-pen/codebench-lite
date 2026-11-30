import unittest

from paginate import paginate


class PaginateTest(unittest.TestCase):
    def setUp(self):
        self.data = list(range(10))

    def test_first_page(self):
        r = paginate(self.data, 1, 3)
        self.assertEqual(r["items"], [0, 1, 2])
        self.assertFalse(r["has_prev"])
        self.assertTrue(r["has_next"])

    def test_middle_page(self):
        r = paginate(self.data, 2, 3)
        self.assertEqual(r["items"], [3, 4, 5])
        self.assertTrue(r["has_prev"] and r["has_next"])

    def test_last_partial_page(self):
        r = paginate(self.data, 4, 3)
        self.assertEqual(r["items"], [9])
        self.assertEqual(r["total_pages"], 4)
        self.assertFalse(r["has_next"])

    def test_exact_division(self):
        r = paginate(self.data, 2, 5)
        self.assertEqual(r["items"], [5, 6, 7, 8, 9])
        self.assertEqual(r["total_pages"], 2)
        self.assertFalse(r["has_next"])

    def test_empty_sequence(self):
        r = paginate([], 1, 5)
        self.assertEqual(r["items"], [])
        self.assertEqual(r["total_pages"], 1)
        self.assertFalse(r["has_prev"] or r["has_next"])

    def test_out_of_range(self):
        for page in (0, -1, 5):
            with self.subTest(page=page):
                with self.assertRaises(ValueError):
                    paginate(self.data, page, 3)

    def test_bad_per_page(self):
        with self.assertRaises(ValueError):
            paginate(self.data, 1, 0)

    def test_metadata_and_tuple_input(self):
        r = paginate(tuple(self.data), 1, 4)
        self.assertEqual(r["page"], 1)
        self.assertEqual(r["per_page"], 4)
        self.assertEqual(r["items"], [0, 1, 2, 3])
        self.assertIsInstance(r["items"], list)


if __name__ == "__main__":
    unittest.main()
