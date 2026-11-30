_MISSING = object()


class Store:
    """In-memory key-value store. `clock` must provide now()."""

    def __init__(self, clock):
        self._clock = clock
        self._data = {}
        self._expires = {}

    @staticmethod
    def _check_ttl(ttl):
        if type(ttl) not in (int, float) or not ttl > 0:
            raise ValueError("ttl must be a positive number")

    def _alive(self, key):
        if key not in self._data:
            return False
        exp = self._expires.get(key)
        return exp is None or self._clock.now() < exp

    def set(self, key, value, ttl=None):
        if ttl is not None:
            self._check_ttl(ttl)
            self._expires[key] = self._clock.now() + ttl
        else:
            self._expires.pop(key, None)
        self._data[key] = value

    def get(self, key, default=None):
        return self._data[key] if self._alive(key) else default

    def delete(self, key):
        """Remove a key; return True if it existed (and was not expired)."""
        alive = self._alive(key)
        self._data.pop(key, None)
        self._expires.pop(key, None)
        return alive

    def ttl(self, key):
        if not self._alive(key):
            raise KeyError(key)
        exp = self._expires.get(key)
        return None if exp is None else exp - self._clock.now()

    def persist(self, key):
        if not self._alive(key) or key not in self._expires:
            return False
        del self._expires[key]
        return True

    def touch(self, key, ttl):
        self._check_ttl(ttl)
        if not self._alive(key):
            return False
        self._expires[key] = self._clock.now() + ttl
        return True

    def purge(self):
        dead = [k for k in self._data if not self._alive(k)]
        for k in dead:
            del self._data[k]
            self._expires.pop(k, None)
        return len(dead)

    def keys(self):
        return sorted(k for k in self._data if self._alive(k))

    def __len__(self):
        return len(self.keys())

    def __contains__(self, key):
        return self._alive(key)
