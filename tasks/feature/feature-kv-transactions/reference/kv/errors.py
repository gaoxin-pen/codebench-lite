class KVError(Exception):
    """Base class for key-value store errors."""


class NoTransaction(KVError):
    """commit() or rollback() without an open transaction."""
