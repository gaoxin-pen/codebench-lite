"""Retry delays.

After the n-th failed attempt (n = 1, 2, ...) a job waits
``min(base * 2 ** (n - 1), cap)`` seconds before it may run again.
"""


class RetryPolicy:
    def __init__(self, base=5, cap=60):
        self.base = base
        self.cap = cap

    def delay_for(self, attempt):
        return min(self.base * 2 ** (attempt - 1), self.cap)
