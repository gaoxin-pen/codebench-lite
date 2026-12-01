"""Priority index of jobs that may become runnable.

Order: higher ``priority`` first; among equal priorities the job with the
smaller ``seq`` first (first enqueued, first served). A job keeps its ``seq``
for its whole life, so a job that failed and is pushed again goes back to its
original place among equal-priority jobs, not to the end of the line.

Entries are removed lazily: an entry whose job is no longer ``pending`` is
dropped when it is met.
"""

import heapq


class ReadyIndex:
    def __init__(self):
        self._heap = []

    def push(self, job):
        heapq.heappush(self._heap, (-job.priority, job.seq, job))

    def pop_best(self, is_ready):
        """Remove and return the best pending job for which ``is_ready(job)``
        is true, or ``None``. Pending jobs that are not ready (delayed or
        waiting for dependencies) stay in the index and must not block jobs
        behind them.
        """
        skipped = []
        found = None
        while self._heap:
            entry = heapq.heappop(self._heap)
            job = entry[2]
            if job.state != "pending":
                continue
            if is_ready(job):
                found = job
                break
            skipped.append(entry)
        for entry in skipped:
            heapq.heappush(self._heap, entry)
        return found

    def __len__(self):
        return sum(1 for entry in self._heap if entry[2].state == "pending")
