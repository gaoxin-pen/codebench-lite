import unittest

from doc import DocError, Document, PositionError


class LegacyTest(unittest.TestCase):
    def test_edits(self):
        d = Document("hello")
        d.insert(5, " world")
        d.delete(0, 1)
        d.append("!")
        self.assertEqual(d.text, "ello world!")

    def test_position_errors(self):
        d = Document("abc")
        for call in (lambda: d.insert(4, "x"), lambda: d.insert(-1, "x"),
                     lambda: d.delete(2, 1), lambda: d.delete(0, 4)):
            with self.assertRaises(PositionError):
                call()
        with self.assertRaises(PositionError):
            d.insert(9, "")
        self.assertEqual(d.text, "abc")


class UndoRedoTest(unittest.TestCase):
    def test_undo_redo_sequence(self):
        d = Document("abc")
        d.insert(1, "XY")
        d.delete(0, 3)
        self.assertEqual(d.text, "bc")
        self.assertTrue(d.undo())
        self.assertEqual(d.text, "aXYbc")
        self.assertTrue(d.undo())
        self.assertEqual(d.text, "abc")
        self.assertFalse(d.undo())
        self.assertTrue(d.redo())
        self.assertEqual(d.text, "aXYbc")
        self.assertTrue(d.redo())
        self.assertEqual(d.text, "bc")
        self.assertFalse(d.redo())

    def test_new_edit_clears_redo(self):
        d = Document("a")
        d.append("b")
        d.undo()
        self.assertTrue(d.can_redo)
        d.append("c")
        self.assertFalse(d.can_redo)
        self.assertFalse(d.redo())
        self.assertEqual(d.text, "ac")

    def test_noop_edits_record_nothing(self):
        d = Document("abc")
        self.assertFalse(d.can_undo)
        d.insert(1, "")
        d.delete(2, 2)
        self.assertFalse(d.can_undo)
        d.append("d")
        d.undo()
        d.insert(0, "")
        d.delete(1, 1)
        self.assertTrue(d.can_redo)
        self.assertTrue(d.redo())
        self.assertEqual(d.text, "abcd")

    def test_flags(self):
        d = Document()
        self.assertEqual((d.can_undo, d.can_redo), (False, False))
        d.append("x")
        self.assertEqual((d.can_undo, d.can_redo), (True, False))
        d.undo()
        self.assertEqual((d.can_undo, d.can_redo), (False, True))

    def test_undo_delete_restores_text(self):
        d = Document("0123456789")
        d.delete(2, 6)
        d.delete(0, 2)
        self.assertEqual(d.text, "6789")
        d.undo()
        self.assertEqual(d.text, "016789")
        d.undo()
        self.assertEqual(d.text, "0123456789")


class GroupTest(unittest.TestCase):
    def test_group_is_one_step(self):
        d = Document("abc")
        d.begin_group()
        d.insert(0, "1")
        d.delete(1, 3)
        d.append("Z")
        d.end_group()
        self.assertEqual(d.text, "1cZ")
        d.undo()
        self.assertEqual(d.text, "abc")
        self.assertFalse(d.can_undo)
        d.redo()
        self.assertEqual(d.text, "1cZ")

    def test_nested_groups(self):
        d = Document()
        d.append("a")
        d.begin_group()
        d.append("b")
        d.begin_group()
        d.append("c")
        d.end_group()
        d.append("d")
        d.end_group()
        self.assertEqual(d.text, "abcd")
        d.undo()
        self.assertEqual(d.text, "a")
        d.undo()
        self.assertEqual(d.text, "")

    def test_empty_group_leaves_nothing(self):
        d = Document("x")
        d.append("y")
        d.undo()
        d.begin_group()
        d.insert(0, "")
        d.end_group()
        self.assertFalse(d.can_undo)
        self.assertTrue(d.can_redo)

    def test_group_clears_redo(self):
        d = Document("x")
        d.append("y")
        d.undo()
        d.begin_group()
        d.append("z")
        d.end_group()
        self.assertFalse(d.can_redo)

    def test_group_errors(self):
        from doc import GroupError

        d = Document("x")
        with self.assertRaises(GroupError) as ctx:
            d.end_group()
        self.assertIsInstance(ctx.exception, DocError)
        d.append("y")
        d.begin_group()
        with self.assertRaises(GroupError):
            d.undo()
        with self.assertRaises(GroupError):
            d.redo()
        d.end_group()
        self.assertTrue(d.undo())

    def test_group_edit_positions_follow_each_other(self):
        d = Document("hello world")
        d.begin_group()
        d.delete(0, 6)
        d.insert(0, "big ")
        d.delete(len(d.text) - 1, len(d.text))
        d.end_group()
        self.assertEqual(d.text, "big worl")
        d.undo()
        self.assertEqual(d.text, "hello world")


class HistoryLimitTest(unittest.TestCase):
    def test_limit(self):
        d = Document("", max_history=2)
        for ch in "abc":
            d.append(ch)
        self.assertTrue(d.undo())
        self.assertTrue(d.undo())
        self.assertFalse(d.undo())
        self.assertEqual(d.text, "a")
        self.assertTrue(d.redo())
        self.assertTrue(d.redo())
        self.assertEqual(d.text, "abc")

    def test_group_counts_once(self):
        d = Document("", max_history=2)
        d.append("1")
        d.begin_group()
        for ch in "abcd":
            d.append(ch)
        d.end_group()
        d.append("2")
        d.undo()
        d.undo()
        self.assertFalse(d.can_undo)
        self.assertEqual(d.text, "1")

    def test_invalid_limits(self):
        for bad in (0, -1, 1.5, True, "2"):
            with self.assertRaises(ValueError):
                Document("x", max_history=bad)
        self.assertEqual(Document("x", max_history=None).text, "x")


if __name__ == "__main__":
    unittest.main()
