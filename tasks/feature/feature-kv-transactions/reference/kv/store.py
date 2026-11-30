from contextlib import contextmanager

from .errors import NoTransaction

_DELETED = object()


class Store:
    """In-memory key-value store with nested transactions."""

    def __init__(self):
        self._data = {}
        self._stack = []  # overlays: key -> value or _DELETED

    def _lookup(self, key):
        for layer in reversed(self._stack):
            if key in layer:
                return layer[key]
        return self._data.get(key, _DELETED)

    def _view(self):
        view = dict(self._data)
        for layer in self._stack:
            for k, v in layer.items():
                if v is _DELETED:
                    view.pop(k, None)
                else:
                    view[k] = v
        return view

    def set(self, key, value):
        if self._stack:
            self._stack[-1][key] = value
        else:
            self._data[key] = value

    def get(self, key):
        v = self._lookup(key)
        if v is _DELETED:
            raise KeyError(key)
        return v

    def delete(self, key):
        if self._lookup(key) is _DELETED:
            raise KeyError(key)
        if self._stack:
            self._stack[-1][key] = _DELETED
        else:
            del self._data[key]

    def keys(self):
        return sorted(self._view())

    def items(self):
        view = self._view()
        return [(k, view[k]) for k in sorted(view)]

    def __len__(self):
        return len(self._view())

    def __contains__(self, key):
        return self._lookup(key) is not _DELETED

    @property
    def depth(self):
        return len(self._stack)

    def begin(self):
        self._stack.append({})

    def rollback(self):
        if not self._stack:
            raise NoTransaction("no open transaction")
        self._stack.pop()

    def commit(self):
        if not self._stack:
            raise NoTransaction("no open transaction")
        top = self._stack.pop()
        if self._stack:
            self._stack[-1].update(top)
            return
        for k, v in top.items():
            if v is _DELETED:
                self._data.pop(k, None)
            else:
                self._data[k] = v

    @contextmanager
    def transaction(self):
        self.begin()
        try:
            yield self
        except BaseException:
            self.rollback()
            raise
        else:
            self.commit()

    def pending(self):
        view = self._view()
        base = self._data
        changed = {k: v for k, v in view.items() if k not in base or base[k] != v}
        deleted = sorted(k for k in base if k not in view)
        return {"set": changed, "deleted": deleted}
