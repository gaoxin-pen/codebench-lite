class Repository:
    """Rebuilds state from events, optionally using snapshots."""

    def __init__(self, store, reducer, initial, snapshot_every=None):
        if snapshot_every is not None and (type(snapshot_every) is not int or snapshot_every < 1):
            raise ValueError("snapshot_every must be None or an int >= 1")
        self._store = store
        self._reducer = reducer
        self._initial = initial
        self._every = snapshot_every

    def append(self, stream, type, data, expected_version=None):
        version = self._store.append(stream, type, data, expected_version)
        if self._every is not None and version % self._every == 0:
            state, _ = self.load(stream, version)
            self._store.save_snapshot(stream, version, state)
        return version

    def load(self, stream, version=None):
        current = self._store.version(stream)
        if version is None:
            version = current
        if type(version) is not int or version < 0 or version > current:
            raise ValueError("bad version %r" % (version,))
        snap = self._store.latest_snapshot(stream, version)
        if snap is None:
            start, state = 0, self._initial()
        else:
            start, state = snap
        for event in self._store.events(stream, start, version):
            state = self._reducer(state, event)
        return state, version
