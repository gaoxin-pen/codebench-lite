class PermError(Exception):
    """Base class for permission-model errors."""


class CycleError(PermError):
    """Raised when a role would inherit from itself."""
