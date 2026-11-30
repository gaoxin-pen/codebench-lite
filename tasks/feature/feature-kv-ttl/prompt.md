The `kvs` package has an in-memory key-value `Store` that takes an injected clock. Add time-to-live support. Existing behaviour must keep working.

- `Store.set(key, value, ttl=None)`: with `ttl` (seconds, an `int` or `float` greater than 0; anything else, including `bool` and NaN, raises `ValueError`; the ttl is validated first, before anything else is looked at or changed) the key expires at `clock.now() + ttl`. A key is expired as soon as `clock.now() >= expires_at`. Setting a key without `ttl` makes it permanent, even if it had a ttl before.
- An expired key behaves as if it did not exist: `get` returns the default, `delete` returns `False`, it is not in `keys()` and not counted by `len()` / `in`.
- `Store.ttl(key)` returns the remaining seconds (`expires_at - now`) for a key with a ttl, `None` for a permanent key, and raises `KeyError` for a missing or expired key.
- `Store.persist(key)` removes the ttl of a live key and returns `True`; it returns `False` for a missing/expired key or one with no ttl.
- `Store.purge()` physically removes all expired entries and returns how many were removed.
- `Store.touch(key, ttl)` gives a live key a new ttl (same validation as `set`, done before checking whether the key is live, so an invalid ttl raises `ValueError` even for a missing or expired key; value unchanged) and returns `True`; `False` for a missing/expired key.
- `Clock.now()` already exists on `ManualClock`; you may add helpers to the clock module if you want, tests only use `ManualClock(start)`, `.now()` and `.advance(seconds)`.
