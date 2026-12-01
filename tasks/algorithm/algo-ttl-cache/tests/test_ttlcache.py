import unittest

from ttlcache import TTLCache


class TTLCacheTest(unittest.TestCase):
    def test_basic_get_put(self):
        c = TTLCache(3)
        c.put("a", 1, 0, 10)
        self.assertEqual(c.get("a", 5), 1)
        self.assertIsNone(c.get("zzz", 5))
        self.assertEqual(c.get("zzz", 5, default="d"), "d")

    def test_expiry_boundary(self):
        c = TTLCache(3)
        c.put("a", 1, 0, 10)
        self.assertEqual(c.get("a", 9), 1)
        self.assertEqual(c.get("a", 9.5), 1)
        self.assertIsNone(c.get("a", 10))
        self.assertEqual(c.get("a", 10, default=-1), -1)

    def test_get_does_not_extend_ttl(self):
        c = TTLCache(3)
        c.put("a", 1, 0, 10)
        self.assertEqual(c.get("a", 9), 1)
        self.assertIsNone(c.get("a", 11))

    def test_lru_eviction(self):
        c = TTLCache(2)
        c.put("a", 1, 0, 100)
        c.put("b", 2, 1, 100)
        c.get("a", 2)
        c.put("c", 3, 3, 100)
        self.assertIsNone(c.get("b", 4))
        self.assertEqual(c.get("a", 4), 1)
        self.assertEqual(c.get("c", 4), 3)

    def test_put_without_get_evicts_oldest(self):
        c = TTLCache(2)
        c.put("a", 1, 0, 100)
        c.put("b", 2, 1, 100)
        c.put("c", 3, 2, 100)
        self.assertIsNone(c.get("a", 3))
        self.assertEqual(c.get("b", 3), 2)

    def test_expired_purged_before_lru_eviction(self):
        c = TTLCache(2)
        c.put("a", 1, 0, 5)
        c.put("b", 2, 1, 100)
        c.get("a", 2)  # a is now most recent, b is least recent
        c.put("c", 3, 6, 100)  # a expired: removed instead of evicting b
        self.assertEqual(c.get("b", 6), 2)
        self.assertEqual(c.get("c", 6), 3)
        self.assertIsNone(c.get("a", 6))

    def test_overwrite_refreshes_value_expiry_and_recency(self):
        c = TTLCache(2)
        c.put("a", 1, 0, 5)
        c.put("b", 2, 1, 100)
        c.put("a", 10, 4, 5)  # expires at 9, now most recent
        c.put("c", 3, 5, 100)  # evicts b
        self.assertEqual(c.get("a", 8), 10)
        self.assertIsNone(c.get("b", 8))
        self.assertIsNone(c.get("a", 9))

    def test_overwrite_at_full_capacity_does_not_evict(self):
        c = TTLCache(2)
        c.put("a", 1, 0, 100)
        c.put("b", 2, 0, 100)
        c.put("a", 3, 1, 100)
        self.assertEqual(c.get("a", 2), 3)
        self.assertEqual(c.get("b", 2), 2)

    def test_size_and_delete(self):
        c = TTLCache(5)
        c.put("a", 1, 0, 5)
        c.put("b", 2, 0, 10)
        c.put("c", 3, 0, 20)
        self.assertEqual(c.size(4), 3)
        self.assertEqual(c.size(5), 2)  # a expires at 5
        self.assertTrue(c.delete("b", 6))
        self.assertFalse(c.delete("b", 6))
        self.assertEqual(c.size(6), 1)
        self.assertFalse(c.delete("a", 7))  # expired entries give False
        self.assertEqual(c.size(19), 1)
        self.assertEqual(c.size(20), 0)

    def test_falsy_values_stored(self):
        c = TTLCache(2)
        c.put("a", 0, 0, 5)
        c.put("b", None, 0, 5)
        self.assertEqual(c.get("a", 1, default="miss"), 0)
        self.assertIsNone(c.get("b", 1, default="miss"))

    def test_errors(self):
        with self.assertRaises(ValueError):
            TTLCache(0)
        c = TTLCache(1)
        with self.assertRaises(ValueError):
            c.put("a", 1, 0, 0)
        with self.assertRaises(ValueError):
            c.put("a", 1, 0, -3)


if __name__ == "__main__":
    unittest.main()
