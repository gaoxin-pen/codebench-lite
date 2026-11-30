import unittest

from todo import Todo, TodoStore, render_all, render_todo


class LegacyTest(unittest.TestCase):
    def test_add_complete_all(self):
        s = TodoStore()
        a = s.add("  buy milk ")
        s.add("walk")
        s.complete(a.id)
        self.assertEqual([t.title for t in s.all()], ["buy milk", "walk"])
        self.assertTrue(s.get(1).done)

    def test_empty_title(self):
        with self.assertRaises(ValueError):
            TodoStore().add("   ")

    def test_render_default(self):
        s = TodoStore()
        s.add("a")
        s.add("b")
        s.complete(2)
        self.assertEqual(render_all(s.all()), "[ ] 1 a\n[x] 2 b")


class PriorityTest(unittest.TestCase):
    def test_default_and_explicit(self):
        s = TodoStore()
        self.assertEqual(s.add("a").priority, 3)
        self.assertEqual(s.add("b", priority=1).priority, 1)
        self.assertEqual(s.add("c", 5).priority, 5)

    def test_invalid_priority_no_id_consumed(self):
        s = TodoStore()
        for bad in (0, 6, -1, 2.0, "2", True, None):
            with self.assertRaises(ValueError):
                s.add("x", bad)
        self.assertEqual(s.all(), [])
        self.assertEqual(s.add("ok").id, 1)

    def test_set_priority(self):
        s = TodoStore()
        s.add("a")
        s.set_priority(1, 2)
        self.assertEqual(s.get(1).priority, 2)
        with self.assertRaises(ValueError):
            s.set_priority(1, 9)
        self.assertEqual(s.get(1).priority, 2)
        with self.assertRaises(KeyError):
            s.set_priority(42, 1)

    def test_sort_by_priority(self):
        s = TodoStore()
        s.add("a", 4)
        s.add("b", 1)
        s.add("c", 4)
        s.add("d", 1)
        self.assertEqual([t.id for t in s.all(sort_by_priority=True)], [2, 4, 1, 3])
        self.assertEqual([t.id for t in s.all()], [1, 2, 3, 4])

    def test_dump_and_load(self):
        s = TodoStore()
        s.add("a", 2)
        rows = s.dump()
        self.assertEqual(rows[0]["priority"], 2)
        s2 = TodoStore.load(rows)
        self.assertEqual(s2.get(1).priority, 2)

    def test_load_old_rows(self):
        s = TodoStore.load([{"id": 4, "title": "old", "done": True}])
        self.assertEqual(s.get(4).priority, 3)
        self.assertEqual(s.add("new").id, 5)
        self.assertEqual(Todo.from_dict({"id": 1, "title": "t"}).priority, 3)

    def test_render_priority(self):
        s = TodoStore()
        s.add("buy milk", 1)
        s.add("plain")
        s.complete(1)
        self.assertEqual(render_todo(s.get(1)), "[x] 1 (P1) buy milk")
        self.assertEqual(render_todo(s.get(2)), "[ ] 2 plain")


if __name__ == "__main__":
    unittest.main()
