class TrackerError(Exception):
    """Base class for tracker errors."""


class InvalidCursor(ValueError):
    """The cursor was not produced by encode_cursor."""
