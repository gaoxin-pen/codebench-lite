import unittest

from kv import KVError, Store


def filled():
    s = Store()
    s.set("a", 1)
    s.set("b", 2)
    return s


class LegacyTest(unittest.TestCase):
    def test_basic(self):
        s = filled()
        self.assertEqual((s.get("a"), len(s), s.keys()), (1, 2, ["a", "b"]))
        self.assertIn("a", s)
        s.delete("a")
        self.assertNotIn("a", s)
        with self.assertRaises(KeyError):
            s.get("a")
        with self.assertRaises(KeyError):
            s.delete("a")


class TransactionTest(unittest.TestCase):
    def test_rollback_restores_everything(self):
        s = filled()
        s.begin()
        s.set("a", 10)
        s.set("c", 3)
        s.delete("b")
        self.assertEqual(s.items(), [("a", 10), ("c", 3)])
        self.assertEqual((len(s), s.keys()), (2, ["a", "c"]))
        self.assertNotIn("b", s)
        s.rollback()
        self.assertEqual(s.items(), [("a", 1), ("b", 2)])
        self.assertEqual(s.depth, 0)

    def test_commit_makes_permanent(self):
        s = filled()
        s.begin()
        s.set("a", 5)
        s.delete("b")
        s.commit()
        self.assertEqual(s.items(), [("a", 5)])
        self.assertEqual(s.depth, 0)

    def test_inner_rollback_keeps_outer_writes(self):
        s = filled()
        s.begin()
        s.set("a", "outer")
        s.begin()
        s.set("a", "inner")
        s.delete("b")
        self.assertEqual(s.depth, 2)
        s.rollback()
        self.assertEqual(s.items(), [("a", "outer"), ("b", 2)])
        s.commit()
        self.assertEqual(s.items(), [("a", "outer"), ("b", 2)])

    def test_inner_commit_undone_by_outer_rollback(self):
        s = filled()
        s.begin()
        s.begin()
        s.set("a", 99)
        s.delete("b")
        s.set("n", 1)
        s.commit()
        self.assertEqual(s.items(), [("a", 99), ("n", 1)])
        s.rollback()
        self.assertEqual(s.items(), [("a", 1), ("b", 2)])

    def test_inner_commit_then_outer_commit(self):
        s = filled()
        s.begin()
        s.begin()
        s.delete("a")
        s.commit()
        s.set("a", "again")
        s.commit()
        self.assertEqual(s.items(), [("a", "again"), ("b", 2)])

    def test_delete_then_set_then_rollback_and_commit_mix(self):
        s = filled()
        s.begin()
        s.delete("a")
        s.begin()
        s.set("a", 7)
        s.commit()
        s.begin()
        s.delete("a")
        s.rollback()
        self.assertEqual(s.get("a"), 7)
        s.rollback()
        self.assertEqual(s.get("a"), 1)

    def test_no_transaction_errors(self):
        from kv import NoTransaction

        s = Store()
        for op in (s.commit, s.rollback):
            with self.assertRaises(NoTransaction) as ctx:
                op()
            self.assertIsInstance(ctx.exception, KVError)
        s.begin()
        s.commit()
        with self.assertRaises(NoTransaction):
            s.commit()

    def test_failed_operations_change_nothing(self):
        s = filled()
        s.begin()
        s.set("c", 3)
        with self.assertRaises(KeyError):
            s.delete("zzz")
        with self.assertRaises(KeyError):
            s.get("zzz")
        s.delete("c")
        with self.assertRaises(KeyError):
            s.delete("c")
        self.assertEqual(s.pending(), {"set": {}, "deleted": []})
        s.rollback()

    def test_context_manager(self):
        s = filled()
        with s.transaction():
            s.set("a", 2)
            with s.transaction():
                s.set("a", 3)
        self.assertEqual(s.get("a"), 3)
        self.assertEqual(s.depth, 0)
        with self.assertRaises(ValueError):
            with s.transaction():
                s.set("a", 100)
                s.delete("b")
                raise ValueError("boom")
        self.assertEqual(s.items(), [("a", 3), ("b", 2)])
        self.assertEqual(s.depth, 0)

    def test_inner_context_failure_caught_outside(self):
        s = filled()
        with s.transaction():
            s.set("x", 1)
            try:
                with s.transaction():
                    s.set("y", 2)
                    raise RuntimeError
            except RuntimeError:
                pass
        self.assertEqual(s.keys(), ["a", "b", "x"])

    def test_pending(self):
        s = filled()
        self.assertEqual(s.pending(), {"set": {}, "deleted": []})
        s.begin()
        s.set("a", 1)           # unchanged value
        s.set("b", 20)          # changed
        s.set("n", 1)
        s.delete("n")           # added then deleted
        s.begin()
        s.set("z", 26)
        s.delete("a")
        self.assertEqual(s.pending(), {"set": {"b": 20, "z": 26}, "deleted": ["a"]})
        s.set("a", 1)           # deleted then restored to the original value
        self.assertEqual(s.pending(), {"set": {"b": 20, "z": 26}, "deleted": []})
        s.commit()
        self.assertEqual(s.pending(), {"set": {"b": 20, "z": 26}, "deleted": []})
        s.commit()
        self.assertEqual(s.pending(), {"set": {}, "deleted": []})


if __name__ == "__main__":
    unittest.main()
