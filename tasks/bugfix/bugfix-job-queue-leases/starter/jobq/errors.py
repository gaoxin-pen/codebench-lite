class LeaseError(Exception):
    """The job is not running under this worker's lease."""
