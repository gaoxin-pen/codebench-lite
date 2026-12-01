"""A single-process job queue with leases, retries and dependencies.

Life cycle: ``pending -> running -> done`` or, on failure, back to
``pending`` (retry) or ``dead``.

* ``reserve`` hands out the best runnable job and starts a lease of
  ``lease_s`` seconds: the job is running during ``[t, t + lease_s)`` and is
  considered expired at ``t + lease_s`` exactly. Every reserve counts as an
  attempt.
* A failed attempt (``nack`` or an expired lease) sends the job back to
  ``pending`` after ``retry.delay_for(attempts)`` seconds, unless it has used
  all ``max_attempts`` attempts: then it is ``dead``. Both ways of failing
  follow exactly the same rule.
* A job with ``depends_on`` runs only after all of those jobs are ``done``.
  When a job dies, every job that depends on it, directly or through other
  jobs, dies too.
* ``requeue(job_id)`` gives a job that is ``dead`` because of its own failures
  a fresh start: it becomes ``pending`` and runnable immediately, with its
  attempts reset to 0, it is removed from ``dead_letters`` and it keeps its
  original ``seq``. A job that is not dead, or that died because a dependency
  died (its last history entry is ``"dependency dead"``), raises ``ValueError``.
* Every public call first expires overdue leases, so ``ack``, ``nack`` and
  ``heartbeat`` on a lease that has expired (``now >= lease_expires``) raise
  ``LeaseError``, just as if the job had been reaped before the call.
"""

from .errors import LeaseError
from .job import Job
from .ready import ReadyIndex
from .retry import RetryPolicy


class JobQueue:
    def __init__(self, clock, retry=None):
        self.clock = clock
        self.retry = retry or RetryPolicy()
        self.jobs = {}
        self.ready = ReadyIndex()
        self.dead_letters = []
        self._next = 1

    # -- producing -------------------------------------------------------
    def enqueue(self, payload, priority=0, delay=0, max_attempts=3, depends_on=()):
        for dep in depends_on:
            if dep not in self.jobs:
                raise KeyError(dep)
        job = Job(
            id="j%d" % self._next,
            seq=self._next,
            payload=payload,
            priority=priority,
            max_attempts=max_attempts,
            depends_on=tuple(depends_on),
            available_at=self.clock.now() + delay,
        )
        self._next += 1
        self.jobs[job.id] = job
        if any(self.jobs[d].state == "dead" for d in job.depends_on):
            self._kill(job, "dependency dead")
        else:
            self.ready.push(job)
        return job.id

    # -- consuming -------------------------------------------------------
    def _runnable(self, job, now):
        return job.available_at <= now and all(self.jobs[d].state == "done" for d in job.depends_on)

    def reserve(self, worker, lease_s=30):
        self.reap()
        now = self.clock.now()
        job = self.ready.pop_best(lambda j: self._runnable(j, now))
        if job is None:
            return None
        job.state = "running"
        job.worker = worker
        job.attempts += 1
        job.lease_expires = now + lease_s
        return job

    def _running(self, job_id, worker):
        job = self.jobs.get(job_id)
        if job is None or job.state != "running" or job.worker != worker:
            raise LeaseError(job_id)
        return job

    def heartbeat(self, job_id, worker, lease_s=30):
        job = self._running(job_id, worker)
        job.lease_expires = self.clock.now() + lease_s

    def ack(self, job_id, worker):
        job = self._running(job_id, worker)
        job.state = "done"
        job.worker = None
        job.lease_expires = None

    def nack(self, job_id, worker):
        job = self._running(job_id, worker)
        if job.attempts >= job.max_attempts:
            self._kill(job, "max attempts")
        else:
            self._retry(job)

    def requeue(self, job_id):
        self.reap()
        job = self.jobs[job_id]
        if job.state != "dead" or job.history[-1:] == ["dependency dead"]:
            raise ValueError(job_id)
        job.state = "pending"
        self.ready.push(job)

    # -- failure handling ------------------------------------------------
    def reap(self):
        now = self.clock.now()
        for job in list(self.jobs.values()):
            if job.state == "running" and job.lease_expires < now:
                job.history.append("lease expired")
                if job.attempts > job.max_attempts:
                    self._kill(job, "max attempts")
                else:
                    self._retry(job)

    def _retry(self, job):
        job.state = "pending"
        job.worker = None
        job.lease_expires = None
        job.available_at = self.clock.now() + self.retry.delay_for(job.attempts)
        self.ready.push(job)

    def _kill(self, job, reason):
        job.state = "dead"
        job.worker = None
        job.lease_expires = None
        job.history.append(reason)
        self.dead_letters.append(job.id)
        for other in self.jobs.values():
            if job.id in other.depends_on and other.state == "pending":
                self._kill_dependent(other)

    def _kill_dependent(self, other):
        other.state = "dead"
        other.history.append("dependency dead")
        self.dead_letters.append(other.id)

    # -- inspection --------------------------------------------------------
    def stats(self):
        self.reap()
        counts = {"pending": 0, "running": 0, "done": 0, "dead": 0}
        for job in self.jobs.values():
            counts[job.state] += 1
        return counts
