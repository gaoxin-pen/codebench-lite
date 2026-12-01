"""Priority index of jobs that may become runnable.

Order: higher ``priority`` first; among equal priorities the job with the
smaller ``seq`` first (first enqueued, first served). A job keeps its ``seq``
for its whole life, so a job that failed and is pushed again goes back to its
original place among equal-priority jobs, not to the end of the line.

Entries are removed lazily: an entry whose job is no longer ``pending`` is
dropped when it is met.
"""

import heapq
import itertools


class ReadyIndex:
    def __init__(self):
        self._heap = []
        self._tie = itertools.count()

    def push(self, job):
        heapq.heappush(self._heap, (-job.priority, next(self._tie), job))

    def pop_best(self, is_ready):
        """Remove and return the best pending job for which ``is_ready(job)``
        is true, or ``None``. Pending jobs that are not ready (delayed or
        waiting for dependencies) stay in the index and must not block jobs
        behind them.
        """
        while self._heap:
            job = self._heap[0][2]
            if job.state != "pending":
                heapq.heappop(self._heap)
                continue
            if is_ready(job):
                heapq.heappop(self._heap)
                return job
            return None
        return None

    def __len__(self):
        return sum(1 for entry in self._heap if entry[2].state == "pending")
