class ESError(Exception):
    """Base class for event-sourcing errors."""


class ConcurrencyError(ESError):
    """The stream version did not match expected_version."""
