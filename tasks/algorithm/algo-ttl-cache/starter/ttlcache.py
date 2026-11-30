class TTLCache:
    """Bounded LRU cache with per-entry expiry and an explicit clock."""

    def __init__(self, capacity):
        raise NotImplementedError

    def put(self, key, value, now, ttl):
        """Store key -> value, alive for now <= t < now + ttl."""
        raise NotImplementedError

    def get(self, key, now, default=None):
        """Return the live value (and refresh recency) or `default`."""
        raise NotImplementedError

    def delete(self, key, now):
        """Remove key; True if it was present and alive at `now`."""
        raise NotImplementedError

    def size(self, now):
        """Number of entries alive at `now`."""
        raise NotImplementedError
