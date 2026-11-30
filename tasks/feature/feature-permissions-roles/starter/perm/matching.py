def matches(pattern, permission):
    """Return True if `pattern` covers `permission` (currently: equality)."""
    return pattern == permission
