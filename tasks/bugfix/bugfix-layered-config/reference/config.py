"""Layered configuration with dotted-path lookups."""

import copy

from merge import deep_merge

_MISSING = object()


class Config:
    """Configuration built from layers plus explicit overrides.

    * Layers are dicts; a later layer overrides an earlier one (deep merge).
      Layers given to the constructor or add_layer() are copied, so changing
      the caller's dict afterwards has no effect.
    * set(path, value) stores an override that beats every layer, including
      layers added later. Intermediate dicts are created as needed, and a
      non-dict value in the way is replaced by a dict.
    * get(path, default=None) looks up a dotted path such as "db.port".
      A missing key (or a path going through a non-dict) returns `default`;
      a key that is present with the value None returns None.
    * get() and to_dict() return copies: modifying them never changes the
      configuration.
    * Changes made through set() or add_layer() are visible to the next
      get() / to_dict() call.
    """

    def __init__(self, *layers):
        self._layers = [copy.deepcopy(layer) for layer in layers]
        self._overrides = {}
        self._resolved = None

    def add_layer(self, layer):
        self._layers.append(copy.deepcopy(layer))
        self._resolved = None

    def _resolve(self):
        if self._resolved is None:
            merged = {}
            for layer in self._layers:
                merged = deep_merge(merged, layer)
            self._resolved = deep_merge(merged, self._overrides)
        return self._resolved

    def get(self, path, default=None):
        node = self._resolve()
        for part in path.split("."):
            if not isinstance(node, dict):
                return default
            if part not in node:
                return default
            node = node[part]
        return copy.deepcopy(node)

    def set(self, path, value):
        parts = path.split(".")
        node = self._overrides
        for part in parts[:-1]:
            if not isinstance(node.get(part), dict):
                node[part] = {}
            node = node[part]
        node[parts[-1]] = copy.deepcopy(value)
        self._resolved = None

    def to_dict(self):
        return copy.deepcopy(self._resolve())
