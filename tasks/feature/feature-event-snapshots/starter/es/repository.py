class Repository:
    """Rebuilds state from events.

    `initial` is a zero-argument function returning a fresh starting state;
    `reducer(state, event)` returns the new state.
    """

    def __init__(self, store, reducer, initial):
        self._store = store
        self._reducer = reducer
        self._initial = initial

    def append(self, stream, type, data, expected_version=None):
        return self._store.append(stream, type, data, expected_version)

    def load(self, stream, version=None):
        """Return (state, version) after folding events up to `version`."""
        current = self._store.version(stream)
        if version is None:
            version = current
        state = self._initial()
        for event in self._store.events(stream, 0, version):
            state = self._reducer(state, event)
        return state, version
