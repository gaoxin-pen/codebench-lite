class Store:
    """In-memory key-value store.

    get(key) and delete(key) raise KeyError for an absent key.
    keys() is sorted.
    """

    def __init__(self):
        self._data = {}

    def set(self, key, value):
        self._data[key] = value

    def get(self, key):
        return self._data[key]

    def delete(self, key):
        del self._data[key]

    def keys(self):
        return sorted(self._data)

    def __len__(self):
        return len(self._data)

    def __contains__(self, key):
        return key in self._data
