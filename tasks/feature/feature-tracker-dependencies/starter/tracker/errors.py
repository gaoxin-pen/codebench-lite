"""All errors raised by the tracker derive from TrackerError.

The command layer (``commands.py``) turns every TrackerError into an
``error: <message>`` line, so messages are user facing.
"""


class TrackerError(Exception):
    """Base class."""


class NotFound(TrackerError):
    """An id does not exist."""


class ValidationError(TrackerError):
    """An argument is invalid or the operation is not allowed in this state."""


class StorageError(TrackerError):
    """A saved file cannot be read."""
