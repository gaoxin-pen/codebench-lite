"""A small least-recently-used cache."""

from collections import OrderedDict


class LRUCache:
    """Cache holding at most `capacity` entries (capacity >= 1).

    * get(key, default=None) returns the stored value or `default` when the
      key is missing. A hit marks the key as most recently used. Stored values
      may be falsy (0, "", None, ...) and must still be returned on a hit.
    * put(key, value) stores the value and marks the key as most recently
      used. When a *new* key is added to a full cache, the least recently used
      entry is evicted first. Updating an existing key never evicts anything.
    * `key in cache` and len(cache) do not change the usage order.
    * keys() lists the keys from least to most recently used.
    """

    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self._data = OrderedDict()

    def get(self, key, default=None):
        if key not in self._data:
            return default
        self._data.move_to_end(key)
        return self._data[key]

    def put(self, key, value):
        if key in self._data:
            self._data.move_to_end(key)
        elif len(self._data) >= self.capacity:
            self._data.popitem(last=False)
        self._data[key] = value

    def keys(self):
        return list(self._data)

    def __contains__(self, key):
        return key in self._data

    def __len__(self):
        return len(self._data)
