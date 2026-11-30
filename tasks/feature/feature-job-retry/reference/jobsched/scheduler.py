from .jobs import Job


class Scheduler:
    """Runs jobs when their time has come. Ids start at 1."""

    def __init__(self, clock):
        self._clock = clock
        self._jobs = {}
        self._next = 1

    def submit(self, name, func, delay=0, retries=0, backoff=1):
        if delay < 0:
            raise ValueError("delay must be >= 0")
        if type(retries) is not int or retries < 0:
            raise ValueError("retries must be an int >= 0")
        if type(backoff) not in (int, float) or not backoff > 0:
            raise ValueError("backoff must be a number > 0")
        job = Job(self._next, name, func, self._clock.now() + delay, retries, backoff)
        self._jobs[job.id] = job
        self._next += 1
        return job.id

    def run_due(self):
        now = self._clock.now()
        due = [j for j in self._jobs.values() if j.status == "pending" and j.run_at <= now]
        due.sort(key=lambda j: (j.run_at, j.id))
        ran = []
        for job in due:
            if job.status != "pending":
                continue
            ran.append(job.name)
            job.attempts += 1
            try:
                job.result = job.func()
                job.status = "done"
            except Exception as exc:  # noqa: BLE001
                job.error = exc
                if job.attempts <= job.retries:
                    job.run_at = self._clock.now() + job.backoff * 2 ** (job.attempts - 1)
                else:
                    job.status = "failed"
        return ran

    def cancel(self, id):
        job = self._jobs[id]
        if job.status != "pending":
            return False
        job.status = "cancelled"
        return True

    def attempts(self, id):
        return self._jobs[id].attempts

    def next_run_at(self, id):
        job = self._jobs[id]
        return job.run_at if job.status == "pending" else None

    def status(self, id):
        return self._jobs[id].status

    def result(self, id):
        return self._jobs[id].result

    def error(self, id):
        return self._jobs[id].error
