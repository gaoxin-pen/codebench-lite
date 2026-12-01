import unittest

from jobq.clock import ManualClock
from jobq.errors import LeaseError
from jobq.queue import JobQueue
from jobq.retry import RetryPolicy


def make(**kw):
    clock = ManualClock()
    return clock, JobQueue(clock, **kw)


def drain(q, worker="w"):
    out = []
    while True:
        job = q.reserve(worker)
        if job is None:
            return out
        out.append(job.payload)
        q.ack(job.id, worker)


class OrderingTest(unittest.TestCase):
    def test_priority_then_fifo(self):
        _, q = make()
        for name, prio in [("a", 1), ("b", 5), ("c", 1), ("d", 5), ("e", 0)]:
            q.enqueue(name, priority=prio)
        self.assertEqual(drain(q), ["b", "d", "a", "c", "e"])

    def test_delayed_high_priority_does_not_block(self):
        clock, q = make()
        q.enqueue("a", priority=9, delay=100)
        q.enqueue("b", priority=1)
        q.enqueue("c", priority=3, delay=50)
        self.assertEqual(q.reserve("w").payload, "b")
        self.assertIsNone(q.reserve("w"))
        clock.advance(50)
        self.assertEqual(q.reserve("w").payload, "c")
        clock.advance(50)
        self.assertEqual(q.reserve("w").payload, "a")

    def test_blocked_by_dependency_does_not_block(self):
        _, q = make()
        first = q.enqueue("first", priority=0)
        q.enqueue("second", priority=9, depends_on=[first])
        q.enqueue("other", priority=1)
        j = q.reserve("w")
        self.assertEqual(j.payload, "other")
        j2 = q.reserve("w")
        self.assertEqual(j2.payload, "first")
        self.assertIsNone(q.reserve("w"))
        q.ack(j2.id, "w")
        self.assertEqual(q.reserve("w").payload, "second")

    def test_skipped_jobs_keep_their_order(self):
        clock, q = make()
        q.enqueue("late1", priority=5, delay=10)
        q.enqueue("late2", priority=5, delay=10)
        q.enqueue("now", priority=1)
        self.assertEqual(q.reserve("w").payload, "now")
        clock.advance(10)
        self.assertEqual(drain(q), ["late1", "late2"])

    def test_retry_keeps_original_place(self):
        clock, q = make(retry=RetryPolicy(base=5, cap=60))
        q.enqueue("one")
        q.enqueue("two")
        job = q.reserve("w")
        self.assertEqual(job.payload, "one")
        q.nack(job.id, "w")  # available again at t=5
        q.enqueue("three")
        clock.advance(5)
        self.assertEqual(drain(q), ["one", "two", "three"])

    def test_retry_vs_later_jobs_while_delayed(self):
        clock, q = make(retry=RetryPolicy(base=5, cap=60))
        q.enqueue("one")
        job = q.reserve("w")
        q.nack(job.id, "w")
        q.enqueue("two")
        self.assertEqual(q.reserve("w").payload, "two")
        clock.advance(5)
        self.assertEqual(q.reserve("w").payload, "one")


class RetryTest(unittest.TestCase):
    def test_policy_delays(self):
        p = RetryPolicy(base=5, cap=60)
        self.assertEqual([p.delay_for(n) for n in range(1, 8)], [5, 10, 20, 40, 60, 60, 60])
        self.assertEqual(RetryPolicy(base=100, cap=60).delay_for(1), 60)
        self.assertEqual(RetryPolicy(base=1, cap=10**9).delay_for(30), 2 ** 29)

    def test_backoff_from_attempt_count(self):
        clock, q = make(retry=RetryPolicy(base=5, cap=60))
        jid = q.enqueue("x", max_attempts=10)
        expected = [5, 10, 20, 40, 60, 60]
        for want in expected:
            job = q.reserve("w")
            self.assertEqual(job.id, jid)
            q.nack(jid, "w")
            self.assertEqual(q.jobs[jid].available_at - clock.now(), want)
            clock.advance(want)


class LeaseTest(unittest.TestCase):
    def test_expiry_is_inclusive_at_deadline(self):
        clock, q = make()
        q.enqueue("x")
        job = q.reserve("w", lease_s=10)
        clock.advance(9)
        q.heartbeat(job.id, "w", lease_s=10)  # now expires at 19
        clock.advance(9)  # t=18
        self.assertEqual(q.stats()["running"], 1)
        clock.advance(1)  # t=19
        self.assertEqual(q.stats()["running"], 0)
        with self.assertRaises(LeaseError):
            q.ack(job.id, "w")

    def test_ack_at_deadline_fails_but_before_works(self):
        clock, q = make()
        q.enqueue("x")
        job = q.reserve("w", lease_s=10)
        clock.advance(9)
        q.ack(job.id, "w")
        self.assertEqual(q.stats()["done"], 1)

        q.enqueue("y")
        job = q.reserve("w", lease_s=10)
        clock.advance(10)
        q.reap()
        with self.assertRaises(LeaseError):
            q.ack(job.id, "w")

    def test_expired_jobs_follow_the_same_attempt_limit_as_nack(self):
        clock, q = make(retry=RetryPolicy(base=1, cap=1))
        jid = q.enqueue("x", max_attempts=2)
        q.reserve("w", lease_s=5)
        clock.advance(5)
        self.assertEqual(q.stats(), {"pending": 1, "running": 0, "done": 0, "dead": 0})
        clock.advance(1)
        job = q.reserve("w", lease_s=5)
        self.assertEqual(job.attempts, 2)
        clock.advance(5)
        self.assertEqual(q.stats(), {"pending": 0, "running": 0, "done": 0, "dead": 1})
        self.assertEqual(q.dead_letters, [jid])
        self.assertIsNone(q.reserve("w"))

    def test_nack_attempt_limit(self):
        clock, q = make(retry=RetryPolicy(base=1, cap=1))
        jid = q.enqueue("x", max_attempts=2)
        job = q.reserve("w")
        q.nack(jid, "w")
        clock.advance(1)
        job = q.reserve("w")
        q.nack(jid, "w")
        self.assertEqual(q.jobs[jid].state, "dead")
        self.assertEqual(q.dead_letters, [jid])

    def test_lease_error_rules(self):
        _, q = make()
        jid = q.enqueue("x")
        with self.assertRaises(LeaseError):
            q.ack(jid, "w")  # not running yet
        q.reserve("w")
        with self.assertRaises(LeaseError):
            q.ack(jid, "other")
        with self.assertRaises(LeaseError):
            q.nack("nope", "w")
        q.ack(jid, "w")
        with self.assertRaises(LeaseError):
            q.ack(jid, "w")


class ExpiryOnEveryCallTest(unittest.TestCase):
    def test_ack_nack_heartbeat_fail_at_deadline_without_reap(self):
        for action in ("ack", "nack", "heartbeat"):
            clock, q = make()
            jid = q.enqueue("x")
            q.reserve("w", lease_s=10)
            clock.advance(10)
            with self.assertRaises(LeaseError, msg=action):
                getattr(q, action)(jid, "w")
            self.assertEqual(q.jobs[jid].state, "pending", action)

    def test_calls_just_before_deadline_succeed(self):
        clock, q = make()
        jid = q.enqueue("x")
        q.reserve("w", lease_s=10)
        clock.advance(9)
        q.heartbeat(jid, "w", lease_s=10)
        clock.advance(9)
        q.ack(jid, "w")
        self.assertEqual(q.jobs[jid].state, "done")

    def test_expired_lease_of_last_attempt_kills_before_enqueue_sees_it(self):
        clock, q = make()
        a = q.enqueue("a", max_attempts=1)
        q.reserve("w", lease_s=10)
        clock.advance(10)
        b = q.enqueue("b", depends_on=[a])
        self.assertEqual(q.jobs[a].state, "dead")
        self.assertEqual(q.jobs[b].state, "dead")

    def test_late_ack_of_old_lease_after_rereserve(self):
        clock, q = make(retry=RetryPolicy(base=1, cap=1))
        jid = q.enqueue("x")
        q.reserve("w1", lease_s=5)
        clock.advance(5)
        self.assertEqual(q.stats()["pending"], 1)
        clock.advance(1)
        job = q.reserve("w2", lease_s=5)
        self.assertEqual(job.id, jid)
        with self.assertRaises(LeaseError):
            q.ack(jid, "w1")
        q.ack(jid, "w2")


class RequeueTest(unittest.TestCase):
    def kill(self, q, clock, jid):
        for _ in range(10):
            clock.advance(100)
            job = q.reserve("w")
            if job is None:
                break
            q.nack(job.id, "w")
        self.assertEqual(q.jobs[jid].state, "dead")

    def test_requeue_resets_attempts_and_runs_now(self):
        clock, q = make(retry=RetryPolicy(base=5, cap=60))
        jid = q.enqueue("x", max_attempts=2)
        self.kill(q, clock, jid)
        self.assertEqual(q.dead_letters, [jid])
        q.requeue(jid)
        self.assertEqual(q.dead_letters, [])
        self.assertEqual(q.stats(), {"pending": 1, "running": 0, "done": 0, "dead": 0})
        job = q.reserve("w")  # runnable at once, no delay
        self.assertEqual(job.id, jid)
        self.assertEqual(job.attempts, 1)
        q.nack(jid, "w")
        self.assertEqual(q.jobs[jid].state, "pending")  # a second attempt is allowed again
        self.assertEqual(q.jobs[jid].available_at, clock.now() + 5)

    def test_requeue_keeps_original_place(self):
        clock, q = make()
        a = q.enqueue("a", max_attempts=1)
        q.enqueue("b")
        self.kill_one(q, a)
        q.requeue(a)
        self.assertEqual(drain(q), ["a", "b"])

    def kill_one(self, q, jid):
        job = q.reserve("w")
        self.assertEqual(job.id, jid)
        q.nack(jid, "w")
        self.assertEqual(q.jobs[jid].state, "dead")

    def test_requeue_validation(self):
        clock, q = make()
        a = q.enqueue("a", max_attempts=1)
        b = q.enqueue("b", depends_on=[a])
        with self.assertRaises(ValueError):
            q.requeue(a)  # pending
        self.kill_one(q, a)
        self.assertEqual(q.jobs[b].state, "dead")
        with self.assertRaises(ValueError):
            q.requeue(b)  # died because of a dependency
        with self.assertRaises(KeyError):
            q.requeue("nope")
        self.assertEqual(sorted(q.dead_letters), sorted([a, b]))

    def test_requeue_dead_by_lease_expiry(self):
        clock, q = make()
        a = q.enqueue("a", max_attempts=1)
        q.reserve("w", lease_s=5)
        clock.advance(5)
        q.requeue(a)  # call first expires the lease, then requeues
        self.assertEqual(q.reserve("w").id, a)


class DependencyTest(unittest.TestCase):
    def build_chain(self):
        clock, q = make(retry=RetryPolicy(base=1, cap=1))
        a = q.enqueue("a", max_attempts=1)
        b = q.enqueue("b", depends_on=[a])
        c = q.enqueue("c", depends_on=[b])
        d = q.enqueue("d", depends_on=[c, a])
        e = q.enqueue("e")
        return clock, q, (a, b, c, d, e)

    def test_failure_cascades_transitively(self):
        _, q, (a, b, c, d, e) = self.build_chain()
        job = q.reserve("w")
        self.assertEqual(job.id, a)
        q.nack(a, "w")
        self.assertEqual({j: q.jobs[j].state for j in (a, b, c, d, e)},
                         {a: "dead", b: "dead", c: "dead", d: "dead", e: "pending"})
        self.assertEqual(q.dead_letters[0], a)
        self.assertEqual(sorted(q.dead_letters), sorted([a, b, c, d]))
        self.assertEqual(len(q.dead_letters), 4)
        self.assertEqual(q.stats(), {"pending": 1, "running": 0, "done": 0, "dead": 4})
        self.assertEqual(q.reserve("w").payload, "e")

    def test_lease_expiry_cascades_too(self):
        clock, q, ids = self.build_chain()
        q.reserve("w", lease_s=5)
        clock.advance(5)
        self.assertEqual(q.stats()["dead"], 4)

    def test_enqueue_on_dead_dependency(self):
        _, q = make()
        a = q.enqueue("a", max_attempts=1)
        q.reserve("w")
        q.nack(a, "w")
        b = q.enqueue("b", depends_on=[a])
        c = q.enqueue("c", depends_on=[b])
        self.assertEqual(q.jobs[b].state, "dead")
        self.assertEqual(q.jobs[c].state, "dead")
        self.assertIsNone(q.reserve("w"))

    def test_dependency_order_and_unknown_dependency(self):
        _, q = make()
        a = q.enqueue("a")
        b = q.enqueue("b", depends_on=[a])
        self.assertEqual(drain(q), ["a", "b"])
        with self.assertRaises(KeyError):
            q.enqueue("x", depends_on=["j999"])

    def test_retry_of_dependency_does_not_kill_dependents(self):
        clock, q = make(retry=RetryPolicy(base=1, cap=1))
        a = q.enqueue("a", max_attempts=2)
        b = q.enqueue("b", depends_on=[a])
        job = q.reserve("w")
        q.nack(a, "w")
        self.assertEqual(q.jobs[b].state, "pending")
        clock.advance(1)
        q.ack(q.reserve("w").id, "w")
        self.assertEqual(q.reserve("w").payload, "b")


if __name__ == "__main__":
    unittest.main()
