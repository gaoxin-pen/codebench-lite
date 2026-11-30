class Store:
    """In-memory key-value store. `clock` must provide now()."""

    def __init__(self, clock):
        self._clock = clock
        self._data = {}

    def set(self, key, value):
        self._data[key] = value

    def get(self, key, default=None):
        return self._data.get(key, default)

    def delete(self, key):
        """Remove a key; return True if it existed."""
        return self._data.pop(key, _MISSING) is not _MISSING

    def keys(self):
        return sorted(self._data)

    def __len__(self):
        return len(self._data)

    def __contains__(self, key):
        return key in self._data


_MISSING = object()
