"""Token-bucket rate limiting with an injectable clock."""


class TokenBucket:
    """A bucket holding at most `capacity` tokens that refills continuously.

    The bucket starts full. It gains `rate` tokens per second of elapsed time
    (as reported by `clock()`, a function returning seconds) but never holds
    more than `capacity`. `allow(cost)` takes `cost` tokens and returns True
    if at least `cost` tokens were available; otherwise it takes nothing and
    returns False.
    """

    def __init__(self, capacity, rate, clock):
        self.capacity = capacity
        self.rate = rate
        self.clock = clock
        self.tokens = capacity
        self.updated = clock()

    def _refill(self):
        now = self.clock()
        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
        self.updated = now

    def allow(self, cost=1):
        self._refill()
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False


class RateLimiter:
    """Independent token buckets per key (user id, IP address, ...).

    Every key gets its own bucket on first use, created with the limiter's
    capacity and rate. Different RateLimiter instances never share state.
    """

    def __init__(self, capacity, rate, clock):
        self._buckets = {}
        self.capacity = capacity
        self.rate = rate
        self.clock = clock

    def allow(self, key, cost=1):
        bucket = self._buckets.get(key)
        if bucket is None:
            bucket = TokenBucket(self.capacity, self.rate, self.clock)
            self._buckets[key] = bucket
        return bucket.allow(cost)
