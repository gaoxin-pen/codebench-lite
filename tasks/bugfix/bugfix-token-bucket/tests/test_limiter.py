import unittest

from limiter import RateLimiter, TokenBucket


class FakeClock:
    def __init__(self, now=0):
        self.now = now

    def __call__(self):
        return self.now

    def advance(self, dt):
        self.now += dt


class TokenBucketTest(unittest.TestCase):
    def test_starts_full_and_drains(self):
        clock = FakeClock()
        b = TokenBucket(3, 1, clock)
        self.assertEqual([b.allow() for _ in range(4)], [True, True, True, False])

    def test_refill_one_token_per_second(self):
        clock = FakeClock()
        b = TokenBucket(3, 1, clock)
        for _ in range(3):
            b.allow()
        clock.advance(1)
        self.assertTrue(b.allow())
        self.assertFalse(b.allow())

    def test_exact_cost_is_allowed(self):
        clock = FakeClock()
        b = TokenBucket(2, 1, clock)
        self.assertTrue(b.allow(2))
        self.assertFalse(b.allow(1))

    def test_idle_does_not_exceed_capacity(self):
        clock = FakeClock()
        b = TokenBucket(3, 1, clock)
        b.allow()
        clock.advance(3600)
        self.assertEqual([b.allow() for _ in range(4)], [True, True, True, False])

    def test_time_not_counted_twice(self):
        clock = FakeClock()
        b = TokenBucket(5, 1, clock)
        for _ in range(5):
            b.allow()
        clock.advance(2)
        self.assertTrue(b.allow())
        self.assertTrue(b.allow())
        self.assertFalse(b.allow())
        self.assertFalse(b.allow())

    def test_denied_request_takes_nothing(self):
        clock = FakeClock()
        b = TokenBucket(3, 1, clock)
        self.assertFalse(b.allow(4))
        self.assertTrue(b.allow(3))

    def test_fractional_refill(self):
        clock = FakeClock()
        b = TokenBucket(1, 2, clock)
        self.assertTrue(b.allow())
        clock.advance(0.25)
        self.assertFalse(b.allow())
        clock.advance(0.25)
        self.assertTrue(b.allow())


class RateLimiterTest(unittest.TestCase):
    def test_keys_are_independent(self):
        clock = FakeClock()
        rl = RateLimiter(1, 1, clock)
        self.assertTrue(rl.allow("a"))
        self.assertFalse(rl.allow("a"))
        self.assertTrue(rl.allow("b"))

    def test_instances_do_not_share_state(self):
        clock = FakeClock()
        one = RateLimiter(1, 1, clock)
        two = RateLimiter(1, 1, clock)
        self.assertTrue(one.allow("k"))
        self.assertTrue(two.allow("k"))
        self.assertFalse(one.allow("k"))

    def test_bucket_created_at_first_use(self):
        clock = FakeClock(100)
        rl = RateLimiter(2, 1, clock)
        clock.advance(50)
        self.assertTrue(rl.allow("a", 2))
        self.assertFalse(rl.allow("a"))


if __name__ == "__main__":
    unittest.main()
