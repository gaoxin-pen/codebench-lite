Bug reports for our in-process job queue (`jobq/`). Time comes from a clock with integer seconds; the intended rules are in the docstrings of `queue.py`, `ready.py` and `retry.py`.

1. `q.enqueue("a", priority=9, delay=100)` then `q.enqueue("b", priority=1)`: at t=0 `q.reserve("w")` returns `None` although `b` could run. A job that cannot run yet (delayed, or waiting for dependencies) must not hold back runnable lower-priority jobs.
2. A job that failed and whose retry delay has passed is served after jobs of the same priority that were enqueued after it; it should be served in its original place.
3. With `RetryPolicy(base=5, cap=60)` the waits after failed attempts 1 to 6 are 5, 10, 20, 40, 80, 160 seconds; expected 5, 10, 20, 40, 60, 60.
4. A job reserved at t=0 with `lease_s=10` can still be acked at t=10, and at t=10 `heartbeat` still extends the lease; the lease is over at t=10. Also the queue is too lenient when leases keep expiring: with `max_attempts=2` a job whose lease expires twice gets a third attempt, whereas two failed attempts via `nack` correctly kill it.
5. If job A dies, a job B depending on A dies, but a job C depending on B stays pending forever.
6. `enqueue` with a dependency on a job whose last attempt's lease has just expired (so the dependency is effectively dead) is not killed immediately.
7. `requeue` (documented in `queue.py`) leaves the job in `dead_letters`, does not reset its attempts (so one more failure kills it again at once). After `requeue` the job must be runnable immediately.

Fix the queue. Everything that already works (lease heartbeat before expiry, `LeaseError` rules, `stats`, dependency ordering, delays, priority ordering) must keep working.
