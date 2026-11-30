class ManualClock:
    """A clock that only moves when told to."""

    def __init__(self, start=0):
        self._now = start

    def now(self):
        return self._now

    def advance(self, seconds):
        if seconds < 0:
            raise ValueError("cannot go back in time")
        self._now += seconds
