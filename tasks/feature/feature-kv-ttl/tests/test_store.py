import unittest

from kvs import ManualClock, Store


class LegacyTest(unittest.TestCase):
    def test_basic(self):
        s = Store(ManualClock())
        s.set("b", 1)
        s.set("a", 2)
        self.assertEqual(s.keys(), ["a", "b"])
        self.assertEqual(len(s), 2)
        self.assertEqual(s.get("a"), 2)
        self.assertEqual(s.get("zz", "d"), "d")
        self.assertTrue(s.delete("a"))
        self.assertFalse(s.delete("a"))
        self.assertIn("b", s)


class TtlTest(unittest.TestCase):
    def setUp(self):
        self.clock = ManualClock(100)
        self.s = Store(self.clock)

    def test_expiry_boundary(self):
        self.s.set("k", "v", ttl=10)
        self.clock.advance(9.5)
        self.assertEqual(self.s.get("k"), "v")
        self.clock.advance(0.5)
        self.assertIsNone(self.s.get("k"))
        self.assertEqual(self.s.get("k", "gone"), "gone")

    def test_expired_hidden_everywhere(self):
        self.s.set("a", 1, ttl=5)
        self.s.set("b", 2)
        self.clock.advance(5)
        self.assertEqual(self.s.keys(), ["b"])
        self.assertEqual(len(self.s), 1)
        self.assertNotIn("a", self.s)
        self.assertFalse(self.s.delete("a"))

    def test_ttl_remaining(self):
        self.s.set("a", 1, ttl=10)
        self.s.set("p", 1)
        self.clock.advance(4)
        self.assertEqual(self.s.ttl("a"), 6)
        self.assertIsNone(self.s.ttl("p"))
        with self.assertRaises(KeyError):
            self.s.ttl("missing")
        self.clock.advance(6)
        with self.assertRaises(KeyError):
            self.s.ttl("a")

    def test_overwrite_without_ttl_makes_permanent(self):
        self.s.set("a", 1, ttl=5)
        self.s.set("a", 2)
        self.clock.advance(100)
        self.assertEqual(self.s.get("a"), 2)
        self.assertIsNone(self.s.ttl("a"))

    def test_overwrite_resets_ttl(self):
        self.s.set("a", 1, ttl=5)
        self.clock.advance(4)
        self.s.set("a", 2, ttl=5)
        self.clock.advance(4)
        self.assertEqual(self.s.get("a"), 2)

    def test_invalid_ttl(self):
        for bad in (0, -1, True, "5", float("nan")):
            with self.assertRaises(ValueError):
                self.s.set("a", 1, ttl=bad)
        self.assertEqual(len(self.s), 0)

    def test_persist(self):
        self.s.set("a", 1, ttl=5)
        self.s.set("p", 1)
        self.assertTrue(self.s.persist("a"))
        self.assertFalse(self.s.persist("a"))
        self.assertFalse(self.s.persist("p"))
        self.assertFalse(self.s.persist("nope"))
        self.clock.advance(50)
        self.assertEqual(self.s.get("a"), 1)

    def test_persist_expired(self):
        self.s.set("a", 1, ttl=5)
        self.clock.advance(5)
        self.assertFalse(self.s.persist("a"))

    def test_touch(self):
        self.s.set("a", 1, ttl=5)
        self.clock.advance(3)
        self.assertTrue(self.s.touch("a", 10))
        self.assertEqual(self.s.ttl("a"), 10)
        self.assertEqual(self.s.get("a"), 1)
        self.clock.advance(10)
        self.assertFalse(self.s.touch("a", 10))
        self.assertFalse(self.s.touch("zzz", 10))
        with self.assertRaises(ValueError):
            self.s.touch("a", 0)

    def test_purge(self):
        self.s.set("a", 1, ttl=1)
        self.s.set("b", 1, ttl=2)
        self.s.set("c", 1, ttl=100)
        self.s.set("d", 1)
        self.clock.advance(2)
        self.assertEqual(self.s.purge(), 2)
        self.assertEqual(self.s.purge(), 0)
        self.assertEqual(self.s.keys(), ["c", "d"])


if __name__ == "__main__":
    unittest.main()
