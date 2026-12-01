"""Summaries over events."""

import copy

from .event import LEVELS
from .stats import percentile, top_services
from .windows import count_by_window


def summarize(events, min_level="DEBUG", since=None, until=None, window=60):
    """Summarize any iterable of events (a list or a one-shot generator).

    Only events with ``level >= min_level`` (order DEBUG < INFO < WARN <
    ERROR) and ``since <= ts < until`` (open ends if ``None``) are used.
    ``median_gap`` is the nearest-rank median (``percentile(..., 50)``) of the
    gaps in seconds between consecutive selected events when ordered by
    timestamp, or ``None`` with fewer than two events.
    """
    floor = LEVELS.index(min_level)
    selected = [
        e
        for e in events
        if LEVELS.index(e.level) >= floor
        and (since is None or e.ts >= since)
        and (until is None or e.ts < until)
    ]
    by_level = {name: 0 for name in LEVELS}
    for e in selected:
        by_level[e.level] += 1
    stamps = sorted(e.ts for e in selected)
    gaps = [b - a for a, b in zip(stamps, stamps[1:])]
    return {
        "total": sum(by_level.values()),
        "by_level": by_level,
        "top_services": top_services(selected, 3),
        "windows": count_by_window(selected, window),
        "median_gap": percentile(gaps, 50),
    }


class CachedReporter:
    """Keeps events and caches summaries. Adding events invalidates the cache;
    two calls with different arguments never share a result.
    """

    def __init__(self, events=()):
        self.events = list(events)
        self._cache = {}

    def add(self, event):
        self.events.append(event)
        self._cache.clear()

    def summary(self, min_level="DEBUG", since=None, until=None, window=60):
        key = (min_level, since, until, window)
        if key not in self._cache:
            self._cache[key] = summarize(self.events, min_level, since, until, window)
        return copy.deepcopy(self._cache[key])
