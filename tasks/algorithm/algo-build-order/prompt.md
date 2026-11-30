Implement two functions in `buildorder.py`. `deps` is a dict mapping a target name (string) to a list of the names it depends on (its prerequisites). Names that only appear as prerequisites are valid targets with no prerequisites of their own. A prerequisite list may contain duplicates, which count once.

`build_order(deps)` returns a list of every name that appears anywhere in `deps` (as a key or a prerequisite), ordered so that each name comes after all of its prerequisites. The order is fully determined: at every step, among the names whose prerequisites have all been placed, pick the smallest by plain string comparison (`<`). So `{"b": ["a"], "c": []}` gives `["a", "b", "c"]`, and `{"z": [], "y": ["x"], "a": ["z"]}` gives `["x", "y", "z", "a"]`. An empty dict gives `[]`. Raise `ValueError` if there is a dependency cycle (including a name depending on itself).

`affected_by(deps, changed)` returns the sorted list of names that must be rebuilt when `changed` changes: `changed` itself plus every name that depends on it directly or transitively. Raise `ValueError` if `changed` does not appear anywhere in `deps`. You may assume `deps` has no cycles here.

The input must not be modified.
