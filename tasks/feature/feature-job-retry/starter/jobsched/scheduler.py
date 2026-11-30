from .jobs import Job


class Scheduler:
    """Runs jobs when their time has come. Ids start at 1.

    submit(name, func, delay=0) schedules func() to run `delay` seconds from
    now (negative delay raises ValueError) and returns the job id.
    run_due() runs every pending job with run_at <= now, ordered by
    (run_at, id), and returns the names run. A job that raises becomes
    "failed" (error(id) returns the exception); otherwise it becomes "done"
    (result(id) returns the return value).
    """

    def __init__(self, clock):
        self._clock = clock
        self._jobs = {}
        self._next = 1

    def submit(self, name, func, delay=0):
        if delay < 0:
            raise ValueError("delay must be >= 0")
        job = Job(self._next, name, func, self._clock.now() + delay)
        self._jobs[job.id] = job
        self._next += 1
        return job.id

    def run_due(self):
        now = self._clock.now()
        due = [j for j in self._jobs.values() if j.status == "pending" and j.run_at <= now]
        due.sort(key=lambda j: (j.run_at, j.id))
        ran = []
        for job in due:
            ran.append(job.name)
            try:
                job.result = job.func()
                job.status = "done"
            except Exception as exc:  # noqa: BLE001
                job.error = exc
                job.status = "failed"
        return ran

    def status(self, id):
        return self._jobs[id].status

    def result(self, id):
        return self._jobs[id].result

    def error(self, id):
        return self._jobs[id].error
