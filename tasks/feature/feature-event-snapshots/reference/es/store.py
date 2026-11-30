import copy
from collections import namedtuple

from .errors import ConcurrencyError

Event = namedtuple("Event", "stream version type data")


class EventStore:
    """Append-only event streams. Versions start at 1 per stream."""

    def __init__(self):
        self._streams = {}
        self._snapshots = {}

    def version(self, stream):
        """Number of events in the stream (0 if unknown)."""
        return len(self._streams.get(stream, ()))

    def append(self, stream, type, data, expected_version=None):
        current = self.version(stream)
        if expected_version is not None and expected_version != current:
            raise ConcurrencyError("expected %d, stream is at %d" % (expected_version, current))
        event = Event(stream, current + 1, type, data)
        self._streams.setdefault(stream, []).append(event)
        return event.version

    def events(self, stream, after=0, upto=None):
        return [e for e in self._streams.get(stream, ())
                if e.version > after and (upto is None or e.version <= upto)]

    def save_snapshot(self, stream, version, state):
        if type(version) is not int or not 1 <= version <= self.version(stream):
            raise ValueError("bad snapshot version %r" % (version,))
        self._snapshots.setdefault(stream, {})[version] = copy.deepcopy(state)

    def latest_snapshot(self, stream, max_version=None):
        snaps = self._snapshots.get(stream, {})
        usable = [v for v in snaps if max_version is None or v <= max_version]
        if not usable:
            return None
        best = max(usable)
        return best, copy.deepcopy(snaps[best])

    def snapshot_versions(self, stream):
        return sorted(self._snapshots.get(stream, {}))
