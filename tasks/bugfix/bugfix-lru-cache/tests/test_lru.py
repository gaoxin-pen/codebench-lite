import unittest

from lru import LRUCache


class LRUTest(unittest.TestCase):
    def test_basic_put_get(self):
        c = LRUCache(2)
        c.put("a", 1)
        self.assertEqual(c.get("a"), 1)
        self.assertIsNone(c.get("zz"))
        self.assertEqual(c.get("zz", "dflt"), "dflt")

    def test_evicts_least_recently_inserted(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.put("c", 3)
        self.assertNotIn("a", c)
        self.assertEqual(c.keys(), ["b", "c"])

    def test_get_refreshes(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.get("a")
        c.put("c", 3)
        self.assertIn("a", c)
        self.assertNotIn("b", c)

    def test_update_existing_in_full_cache_does_not_evict(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.put("b", 20)
        self.assertEqual(len(c), 2)
        self.assertEqual(c.get("a"), 1)
        self.assertEqual(c.get("b"), 20)

    def test_update_refreshes_order(self):
        c = LRUCache(3)
        for k in "abc":
            c.put(k, k)
        c.put("a", "A")
        self.assertEqual(c.keys(), ["b", "c", "a"])
        c.put("d", "d")
        self.assertEqual(c.keys(), ["c", "a", "d"])

    def test_falsy_values(self):
        c = LRUCache(3)
        c.put("zero", 0)
        c.put("empty", "")
        c.put("none", None)
        self.assertEqual(c.get("zero", "miss"), 0)
        self.assertEqual(c.get("empty", "miss"), "")
        self.assertIsNone(c.get("none", "miss"))

    def test_contains_and_len_do_not_refresh(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        self.assertIn("a", c)
        self.assertEqual(len(c), 2)
        c.put("c", 3)
        self.assertNotIn("a", c)

    def test_miss_does_not_change_order(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.get("nope")
        self.assertEqual(c.keys(), ["a", "b"])

    def test_capacity_one(self):
        c = LRUCache(1)
        c.put("a", 1)
        c.put("b", 2)
        self.assertEqual(c.keys(), ["b"])

    def test_invalid_capacity(self):
        with self.assertRaises(ValueError):
            LRUCache(0)


if __name__ == "__main__":
    unittest.main()
