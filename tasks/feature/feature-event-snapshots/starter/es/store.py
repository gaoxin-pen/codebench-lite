from collections import namedtuple

from .errors import ConcurrencyError

Event = namedtuple("Event", "stream version type data")


class EventStore:
    """Append-only event streams. Versions start at 1 per stream."""

    def __init__(self):
        self._streams = {}

    def version(self, stream):
        """Number of events in the stream (0 if unknown)."""
        return len(self._streams.get(stream, ()))

    def append(self, stream, type, data, expected_version=None):
        """Append an event and return its version.

        If expected_version is not None and differs from the current version,
        raise ConcurrencyError and store nothing.
        """
        current = self.version(stream)
        if expected_version is not None and expected_version != current:
            raise ConcurrencyError("expected %d, stream is at %d" % (expected_version, current))
        event = Event(stream, current + 1, type, data)
        self._streams.setdefault(stream, []).append(event)
        return event.version

    def events(self, stream, after=0, upto=None):
        """Events with after < version <= upto (upto None = no limit)."""
        return [e for e in self._streams.get(stream, ())
                if e.version > after and (upto is None or e.version <= upto)]
