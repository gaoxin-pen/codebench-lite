class ManualClock:
    """A clock that only moves when advanced."""

    def __init__(self, start=0):
        self._now = start

    def now(self):
        return self._now

    def advance(self, seconds):
        self._now += seconds
