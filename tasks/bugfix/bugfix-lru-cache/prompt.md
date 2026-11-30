The page-fragment cache built on `LRUCache` in `lru.py` evicts the wrong entries:

- Reading an entry does not protect it: with capacity 2, `put("a", 1); put("b", 2); get("a"); put("c", 3)` evicts `a` although it was just used (`b` should go).
- Refreshing an entry in a full cache throws another entry away. With capacity 2 and `a`, `b` stored, `put("b", 20)` should simply update `b`; instead `a` disappears.
- Cached values that are falsy (`0`, `""`, `None`) are reported as misses and the `default` is returned instead.

Fix `LRUCache` to follow its docstring.
