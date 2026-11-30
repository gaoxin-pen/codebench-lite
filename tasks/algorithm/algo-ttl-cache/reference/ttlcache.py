from collections import OrderedDict


class TTLCache:
    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self._cap = capacity
        self._d = OrderedDict()  # key -> (value, expires)

    def _purge(self, now):
        dead = [k for k, (_, exp) in self._d.items() if now >= exp]
        for k in dead:
            del self._d[k]

    def put(self, key, value, now, ttl):
        if ttl <= 0:
            raise ValueError("ttl must be > 0")
        self._purge(now)
        if key in self._d:
            del self._d[key]
        elif len(self._d) >= self._cap:
            self._d.popitem(last=False)
        self._d[key] = (value, now + ttl)

    def get(self, key, now, default=None):
        item = self._d.get(key)
        if item is None:
            return default
        if now >= item[1]:
            del self._d[key]
            return default
        self._d.move_to_end(key)
        return item[0]

    def delete(self, key, now):
        item = self._d.pop(key, None)
        return item is not None and now < item[1]

    def size(self, now):
        return sum(1 for _, exp in self._d.values() if now < exp)
