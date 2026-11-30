import unittest

from jobsched import ManualClock, Scheduler


class Flaky:
    def __init__(self, fail_times, exc=RuntimeError):
        self.calls = 0
        self.fail_times = fail_times
        self.exc = exc

    def __call__(self):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise self.exc("boom %d" % self.calls)
        return "ok%d" % self.calls


class LegacyTest(unittest.TestCase):
    def test_order_and_delay(self):
        clock = ManualClock(10)
        s = Scheduler(clock)
        s.submit("late", lambda: 1, delay=5)
        s.submit("b", lambda: 2)
        s.submit("a", lambda: 3)
        self.assertEqual(s.run_due(), ["b", "a"])
        self.assertEqual(s.run_due(), [])
        clock.advance(5)
        self.assertEqual(s.run_due(), ["late"])
        self.assertEqual(s.status(1), "done")
        self.assertEqual(s.result(1), 1)

    def test_failure_without_retries(self):
        s = Scheduler(ManualClock())
        jid = s.submit("x", Flaky(5))
        s.run_due()
        self.assertEqual(s.status(jid), "failed")
        self.assertIsInstance(s.error(jid), RuntimeError)

    def test_negative_delay(self):
        with self.assertRaises(ValueError):
            Scheduler(ManualClock()).submit("x", lambda: 1, delay=-1)


class RetryTest(unittest.TestCase):
    def test_backoff_schedule(self):
        clock = ManualClock(100)
        s = Scheduler(clock)
        f = Flaky(3)
        jid = s.submit("job", f, retries=3, backoff=2)
        self.assertEqual(s.run_due(), ["job"])
        self.assertEqual(s.status(jid), "pending")
        self.assertEqual(s.next_run_at(jid), 102)
        clock.advance(1)
        self.assertEqual(s.run_due(), [])
        clock.advance(1)
        self.assertEqual(s.run_due(), ["job"])
        self.assertEqual(s.next_run_at(jid), 102 + 4)
        clock.advance(10)
        self.assertEqual(s.run_due(), ["job"])
        self.assertEqual(s.next_run_at(jid), 112 + 8)
        clock.advance(8)
        self.assertEqual(s.run_due(), ["job"])
        self.assertEqual(s.status(jid), "done")
        self.assertEqual(s.result(jid), "ok4")
        self.assertEqual(s.attempts(jid), 4)
        self.assertIsNone(s.next_run_at(jid))

    def test_exhausted_retries_fail_with_last_error(self):
        clock = ManualClock()
        s = Scheduler(clock)
        f = Flaky(10)
        jid = s.submit("job", f, retries=2)
        for _ in range(5):
            s.run_due()
            clock.advance(100)
        self.assertEqual(f.calls, 3)
        self.assertEqual(s.status(jid), "failed")
        self.assertEqual(str(s.error(jid)), "boom 3")
        self.assertEqual(s.attempts(jid), 3)

    def test_at_most_once_per_call(self):
        clock = ManualClock()
        s = Scheduler(clock)
        f = Flaky(1)
        s.submit("a", f, retries=1, backoff=0.5)
        self.assertEqual(s.run_due(), ["a"])
        self.assertEqual(s.run_due(), [])
        clock.advance(0.5)
        self.assertEqual(s.run_due(), ["a"])

    def test_attempts_before_run(self):
        s = Scheduler(ManualClock())
        jid = s.submit("a", lambda: 1, delay=3)
        self.assertEqual(s.attempts(jid), 0)
        self.assertEqual(s.next_run_at(jid), 3)

    def test_invalid_args_submit_nothing(self):
        s = Scheduler(ManualClock())
        for kw in ({"retries": -1}, {"retries": 1.0}, {"retries": True},
                   {"backoff": 0}, {"backoff": -2}, {"backoff": True}, {"backoff": "1"}):
            with self.assertRaises(ValueError):
                s.submit("x", lambda: 1, **kw)
        self.assertEqual(s.submit("ok", lambda: 1), 1)

    def test_cancel(self):
        clock = ManualClock()
        s = Scheduler(clock)
        a = s.submit("a", lambda: 1)
        b = s.submit("b", Flaky(1), retries=1)
        self.assertTrue(s.cancel(a))
        self.assertFalse(s.cancel(a))
        self.assertEqual(s.status(a), "cancelled")
        self.assertEqual(s.run_due(), ["b"])
        self.assertTrue(s.cancel(b))
        self.assertIsNone(s.next_run_at(b))
        clock.advance(10)
        self.assertEqual(s.run_due(), [])
        with self.assertRaises(KeyError):
            s.cancel(99)

    def test_cancel_done_job(self):
        s = Scheduler(ManualClock())
        a = s.submit("a", lambda: 1)
        s.run_due()
        self.assertFalse(s.cancel(a))
        self.assertEqual(s.status(a), "done")

    def test_cancel_from_inside_a_job(self):
        s = Scheduler(ManualClock())
        ids = {}
        ids["first"] = s.submit("first", lambda: s.cancel(ids["second"]))
        ids["second"] = s.submit("second", lambda: 1)
        self.assertEqual(s.run_due(), ["first"])
        self.assertEqual(s.status(ids["second"]), "cancelled")

    def test_submit_from_inside_waits_for_next_call(self):
        s = Scheduler(ManualClock())
        s.submit("outer", lambda: s.submit("inner", lambda: 1))
        self.assertEqual(s.run_due(), ["outer"])
        self.assertEqual(s.run_due(), ["inner"])


if __name__ == "__main__":
    unittest.main()
