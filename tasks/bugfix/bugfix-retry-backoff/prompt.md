`retry` in `retry.py` is used by our uploader. Operators report:

- When all attempts fail, the call just returns `None` and the failure goes unnoticed; the final exception should be raised.
- With `base_delay=1` the first retry waits 2 seconds instead of 1 (the delays are 2, 4, 8, ... instead of 1, 2, 4, ...).
- After the last failed attempt the function still sleeps once more before giving up, which wastes time at shutdown.

Fix `retry` so it behaves as documented.
