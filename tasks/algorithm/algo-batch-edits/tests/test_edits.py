import unittest

from edits import apply_edits


class ApplyEditsTest(unittest.TestCase):
    def test_single_ops(self):
        self.assertEqual(apply_edits("hello world", [(0, 5, "HELLO")]), "HELLO world")
        self.assertEqual(apply_edits("hello world", [(5, 5, ",")]), "hello, world")
        self.assertEqual(apply_edits("hello world", [(5, 6, "")]), "helloworld")

    def test_empty_inputs(self):
        self.assertEqual(apply_edits("abc", []), "abc")
        self.assertEqual(apply_edits("", []), "")
        self.assertEqual(apply_edits("", [(0, 0, "x")]), "x")

    def test_simultaneous_original_offsets(self):
        self.assertEqual(apply_edits("hello world", [(0, 5, "Hi"), (6, 11, "there")]), "Hi there")
        self.assertEqual(apply_edits("hello world", [(0, 5, "a much longer greeting"), (6, 11, "W")]),
                         "a much longer greeting W")

    def test_unsorted_input(self):
        self.assertEqual(apply_edits("hello world", [(6, 11, "X"), (0, 5, "Y")]), "Y X")

    def test_same_point_insertions_keep_input_order(self):
        self.assertEqual(apply_edits("abcdef", [(3, 3, "A"), (3, 3, "B")]), "abcABdef")
        self.assertEqual(apply_edits("abcdef", [(3, 3, "B"), (3, 3, "A")]), "abcBAdef")

    def test_insertion_vs_range_ordering(self):
        self.assertEqual(apply_edits("abcdef", [(2, 4, "X"), (2, 2, "I")]), "abIXef")
        self.assertEqual(apply_edits("abcdef", [(2, 4, "X"), (4, 4, "I")]), "abXIef")
        self.assertEqual(apply_edits("abcdef", [(2, 2, "b"), (2, 4, "X"), (4, 4, "a"), (2, 2, "c")]), "abbcXaef")

    def test_touching_ranges(self):
        self.assertEqual(apply_edits("abcdef", [(0, 2, "X"), (2, 4, "Y")]), "XYef")
        self.assertEqual(apply_edits("abcdef", [(2, 4, "Y"), (0, 2, "X"), (4, 6, "Z")]), "XYZ")

    def test_ends_of_text(self):
        self.assertEqual(apply_edits("abcdef", [(0, 0, "<"), (6, 6, ">")]), "<abcdef>")
        self.assertEqual(apply_edits("abcdef", [(0, 6, "")]), "")

    def test_overlaps_raise(self):
        bad = [
            [(0, 3, "x"), (2, 5, "y")],
            [(1, 3, ""), (1, 3, "")],
            [(1, 4, "x"), (2, 2, "y")],
            [(2, 2, "y"), (1, 4, "x")],
            [(0, 6, "x"), (3, 4, "y")],
            [(3, 4, "y"), (0, 6, "x")],
            [(0, 2, "a"), (2, 4, "b"), (3, 5, "c")],
        ]
        for edits in bad:
            with self.subTest(edits=edits):
                with self.assertRaises(ValueError):
                    apply_edits("abcdef", edits)

    def test_out_of_range_raise(self):
        for edit in [(-1, 2, "x"), (3, 2, "x"), (0, 7, "x"), (7, 7, "x")]:
            with self.subTest(edit=edit):
                with self.assertRaises(ValueError):
                    apply_edits("abcdef", [edit])

    def test_input_not_modified(self):
        edits = [(4, 5, "x"), (0, 1, "y")]
        apply_edits("abcdef", edits)
        self.assertEqual(edits, [(4, 5, "x"), (0, 1, "y")])

    def test_accepts_lists(self):
        self.assertEqual(apply_edits("abc", [[1, 2, "X"]]), "aXc")


if __name__ == "__main__":
    unittest.main()
