The `todo` package keeps a small todo list. Add priorities. Everything that works today must keep working.

- A todo gets an integer `priority` from 1 (most urgent) to 5 (least urgent). The default is 3.
- `TodoStore.add(title, priority=3)` accepts the priority. A priority that is not an `int` (a `bool` does not count as an int here) or is outside 1..5 raises `ValueError`, and nothing is added (the next id is not consumed).
- `TodoStore.set_priority(id, priority)` changes it, with the same validation. An unknown id raises `KeyError`.
- `TodoStore.all(sort_by_priority=False)`: with `True`, return the todos sorted by priority ascending, ties by id ascending. Default behaviour (id order) is unchanged.
- `Todo.to_dict()` gains a `"priority"` key. `Todo.from_dict()` and `TodoStore.load()` must still accept old rows without `"priority"` (priority 3).
- `render_todo` is unchanged for priority 3. For any other priority it puts `(P<n>)` after the id, e.g. `[ ] 1 (P1) buy milk`.
