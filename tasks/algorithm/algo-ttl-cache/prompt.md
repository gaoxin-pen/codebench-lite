Implement class `TTLCache` in `ttlcache.py`: a bounded cache whose entries expire. Time is passed explicitly as the `now` argument of every call (an integer or float; callers never move it backwards), so no real clock is used.

- `TTLCache(capacity)`: raises `ValueError` if `capacity < 1`.
- `put(key, value, now, ttl)`: stores the value; it is alive for `now <= t < now + ttl` (at `t == now + ttl` it is already expired). Raises `ValueError` if `ttl <= 0`. Putting an existing live key replaces its value and expiry and makes it the most recently used. Before inserting a *new* key, all entries expired at `now` are removed first; only if the cache is still at capacity is the least recently used live entry evicted.
- `get(key, now, default=None)`: returns the value if the key is present and alive at `now` and marks it most recently used (its expiry is not extended). An expired entry is removed and `default` is returned. Missing key returns `default`.
- `delete(key, now)`: removes the key; returns `True` if it was present and alive at `now`, otherwise `False` (an expired entry is removed too but gives `False`).
- `size(now)`: number of entries alive at `now`.

Only `put` of a new key and `get` change recency; `size` and `delete` do not matter for ordering.
