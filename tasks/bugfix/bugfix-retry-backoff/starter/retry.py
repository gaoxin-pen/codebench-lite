"""Retry a callable with exponential backoff."""

import time


def retry(fn, attempts=3, base_delay=0.5, max_delay=30.0,
          retry_on=(Exception,), sleep=time.sleep):
    """Call `fn()` until it succeeds and return its result.

    * `fn` is called at most `attempts` times in total (attempts >= 1,
      otherwise ValueError).
    * Only exceptions that are instances of `retry_on` trigger a retry; any
      other exception propagates immediately without sleeping.
    * Before the n-th retry (n = 1, 2, ...) `sleep(delay)` is called with
      delay = min(base_delay * 2 ** (n - 1), max_delay). So the first retry
      waits `base_delay`, the second twice that, and so on.
    * No sleep happens after the final failed attempt: the last exception is
      re-raised instead.
    """
    if attempts < 1:
        raise ValueError("attempts must be at least 1")
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except retry_on as exc:
            last_error = exc
            delay = min(base_delay * 2 ** attempt, max_delay)
            sleep(delay)
    return None
