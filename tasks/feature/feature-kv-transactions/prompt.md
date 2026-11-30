The `kv` package has a small in-memory `Store`. Add nested transactions. Existing behaviour must keep working. Stored values are treated as immutable (never mutated in place), so you do not need to copy them.

- `store.begin()` opens a transaction. Transactions nest to any depth. `store.depth` is the number of open transactions (0 when none).
- Inside a transaction every read (`get`, `in`, `len`, `keys`, `items`) sees the writes made so far by the open transactions, including deletions. There is only one store object, so this simply means the store reflects the writes immediately.
- `store.rollback()` discards every write made since the innermost open `begin()` and closes that transaction; the store is exactly as it was at that `begin()`. Rolling back an inner transaction never affects the outer one's own earlier writes.
- `store.commit()` closes the innermost transaction and keeps its writes. If it was nested, the writes become part of the enclosing transaction, so they are still undone if the enclosing transaction is rolled back. Committing the outermost transaction makes the writes permanent.
- `commit()` or `rollback()` with no open transaction raises the new `NoTransaction` (a subclass of `KVError`, in `kv/errors.py`, importable from `kv`).
- `with store.transaction():` is a context manager that calls `begin()`, then `commit()` when the block ends normally, or `rollback()` when it raises (the exception propagates).
- `store.pending()` reports how the store currently differs from its state before the outermost open transaction began, as `{"set": {key: value, ...}, "deleted": [keys, sorted]}`. `set` holds keys that are new or whose value now differs from the original (`!=`); `deleted` holds keys that existed originally and are now absent. A key that was added and then deleted, or changed and changed back, appears in neither. Outside any transaction it returns `{"set": {}, "deleted": []}`.
- `store.items()` returns the `(key, value)` pairs sorted by key.
- A failing operation (`get`/`delete` of an absent key raising `KeyError`) must not change anything, inside a transaction too.
