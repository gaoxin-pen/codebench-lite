The `es` package is a tiny event-sourcing setup: `EventStore` keeps append-only streams of events, `Repository` rebuilds state by folding a reducer over a stream. Add snapshots so loads do not have to replay everything. Existing behaviour must keep working (see the starter docstrings).

**Store** (`es/store.py`) gains:
- `save_snapshot(stream, version, state)`: remembers a deep copy of `state` as the state after `version` events (`1 <= version <= store.version(stream)`, otherwise `ValueError`). Saving again for the same version replaces it.
- `latest_snapshot(stream, max_version=None)`: returns `(version, state)` for the snapshot with the highest version that is `<= max_version` (no limit if `None`), or `None` if there is none. The returned state is a fresh deep copy each time, so callers may mutate it freely.
- `snapshot_versions(stream)`: sorted list of the versions that have a snapshot (empty for unknown streams).

**Repository** (`es/repository.py`): `Repository(store, reducer, initial, snapshot_every=None)`.
- `snapshot_every` is `None` or an `int >= 1` (bool is not accepted), otherwise `ValueError`.
- After `Repository.append` stores an event and the stream's new version `v` is a multiple of `snapshot_every`, the repository saves a snapshot of the state at version `v` (the fold of events `1..v` from `initial()`). A failed append (for example `ConcurrencyError`) saves nothing. Events appended directly through `EventStore.append` never trigger snapshots.
- `load(stream, version=None)` returns `(state, version)` as before, but starts from the latest snapshot whose version is `<=` the requested version and folds only the remaining events, calling the reducer once per folded event. With a snapshot exactly at the requested version the reducer is not called at all. With no usable snapshot it folds from `initial()` as before.
- The reducer is `reducer(state, event) -> state` and may mutate `state` in place and return it. Therefore neither snapshots nor loaded states may share mutable data with each other or with the store: mutating a state returned by `load` must never change later loads or stored snapshots, and a snapshot must not change when more events are appended afterwards.
- A `version` argument to `load` that is negative or greater than the stream's current version raises `ValueError`. Unknown streams load as `(initial(), 0)`.
