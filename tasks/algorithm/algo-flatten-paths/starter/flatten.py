def flatten(obj):
    """Nested dicts/lists -> flat dict of path -> leaf."""
    raise NotImplementedError


def unflatten(flat):
    """Inverse of flatten. ValueError on malformed or conflicting paths."""
    raise NotImplementedError
