def matches(pattern, permission):
    """Return True if `pattern` covers `permission`."""
    if pattern == "*":
        return True
    if pattern.endswith(":*") and len(pattern) > 2:
        return permission.startswith(pattern[:-1])
    return pattern == permission
