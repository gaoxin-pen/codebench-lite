"""Time source. The queue only ever calls ``clock.now()`` (integer seconds)."""


class ManualClock:
    def __init__(self, start=0):
        self._now = start

    def now(self):
        return self._now

    def advance(self, seconds):
        self._now += seconds
