import unittest

from retry import retry


class Flaky:
    def __init__(self, failures, exc=ValueError):
        self.failures = failures
        self.exc = exc
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.calls <= self.failures:
            raise self.exc("fail %d" % self.calls)
        return "ok"


class RetryTest(unittest.TestCase):
    def setUp(self):
        self.sleeps = []

    def test_success_first_try_no_sleep(self):
        f = Flaky(0)
        self.assertEqual(retry(f, sleep=self.sleeps.append), "ok")
        self.assertEqual(f.calls, 1)
        self.assertEqual(self.sleeps, [])

    def test_backoff_sequence(self):
        f = Flaky(3)
        self.assertEqual(retry(f, attempts=5, base_delay=1, sleep=self.sleeps.append), "ok")
        self.assertEqual(self.sleeps, [1, 2, 4])
        self.assertEqual(f.calls, 4)

    def test_exhausted_raises_last_exception(self):
        f = Flaky(10)
        with self.assertRaises(ValueError) as ctx:
            retry(f, attempts=3, base_delay=1, sleep=self.sleeps.append)
        self.assertEqual(str(ctx.exception), "fail 3")
        self.assertEqual(f.calls, 3)

    def test_no_sleep_after_last_attempt(self):
        f = Flaky(10)
        with self.assertRaises(ValueError):
            retry(f, attempts=3, base_delay=1, sleep=self.sleeps.append)
        self.assertEqual(self.sleeps, [1, 2])

    def test_max_delay_cap(self):
        f = Flaky(10)
        with self.assertRaises(ValueError):
            retry(f, attempts=6, base_delay=1, max_delay=3, sleep=self.sleeps.append)
        self.assertEqual(self.sleeps, [1, 2, 3, 3, 3])

    def test_unlisted_exception_propagates_immediately(self):
        f = Flaky(5, exc=KeyError)
        with self.assertRaises(KeyError):
            retry(f, attempts=4, retry_on=(ValueError,), sleep=self.sleeps.append)
        self.assertEqual(f.calls, 1)
        self.assertEqual(self.sleeps, [])

    def test_listed_exception_retried(self):
        f = Flaky(1, exc=KeyError)
        self.assertEqual(retry(f, retry_on=(KeyError, ValueError), sleep=self.sleeps.append), "ok")

    def test_single_attempt(self):
        f = Flaky(1)
        with self.assertRaises(ValueError):
            retry(f, attempts=1, sleep=self.sleeps.append)
        self.assertEqual(self.sleeps, [])

    def test_invalid_attempts(self):
        with self.assertRaises(ValueError):
            retry(lambda: 1, attempts=0, sleep=self.sleeps.append)


if __name__ == "__main__":
    unittest.main()
