Implement `flatten(obj)` and `unflatten(flat)` in `flatten.py`, converting between nested JSON-like data (dicts with string keys, lists, and scalar leaves) and a flat dict from path strings to leaf values.

Path syntax: a dict key is appended as `.key` (no leading dot at the start of the path); a list index is appended as `[i]`. Examples: `{"a": {"b": 1}}` -> `{"a.b": 1}`; `{"a": [1, {"b": 2}]}` -> `{"a[0]": 1, "a[1].b": 2}`; the top-level list `[5, 6]` -> `{"[0]": 5, "[1]": 6}`; `{"m": [[1, 2]]}` -> `{"m[0][0]": 1, "m[0][1]": 2}`.

`flatten(obj)`:
- A leaf is anything that is not a dict or list (numbers, strings, `None`, booleans...). A scalar at the top level gives `{"": value}`.
- An empty dict or empty list is itself a leaf at its path: `{"a": {}}` -> `{"a": {}}`, and a top-level `{}` -> `{"": {}}`.
- Dict keys must be non-empty strings containing none of `.`, `[`, `]`; otherwise raise `ValueError`.

`unflatten(flat)` is the inverse for any output of `flatten`:
- The empty dict `{}` gives `{}`. The path `""` is only valid as the single entry, and returns its value as is.
- Values in `flat` are leaves and are returned unchanged, even if they are dicts or lists.
- A path is a key or `[i]` followed by any number of `.key` / `[i]` parts. Keys are non-empty and free of `.[]`; indices are ASCII digits without leading zeros (`0` itself is fine). A badly formed path raises `ValueError`.
- Nodes reached by keys are dicts; nodes reached by indices are lists. Raise `ValueError` if the same node is used both ways, if a path is both a leaf and a prefix of another path (`"a"` and `"a.b"`), or if the indices used in a list are not exactly `0..n-1` (no gaps).
