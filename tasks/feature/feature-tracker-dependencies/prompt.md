The `tracker` package is a small task tracker (store with undo/redo, versioned JSON persistence, text command interface). Add **task dependencies**: a task can be blocked by other tasks that must be done first. Existing behaviour must keep working, including undo/redo of every operation and loading of old saved files. Read the docstrings of `tracker.py` (journal invariant) and `storage.py` (versioning) first.

### Model and API
- `Task.blocked_by` is a list of task ids, kept sorted, without duplicates. It is part of `Task.to_dict()` / `Task.from_dict()` (a dict without the key means `[]`).
- `tracker.block(task_id, by_id)` makes `task_id` depend on `by_id` and returns the task. It works for open and done tasks alike. Checks, in this order:
  1. `NotFound` if either id does not exist (`task_id` is checked first; existing message format `no such task: <id>`);
  2. `CycleError` (new, subclass of `TrackerError`) if the dependency would make a task depend on itself, directly (`task_id == by_id`) or through a chain of other tasks. Message: `blocking task <task_id> by task <by_id> would create a dependency cycle`;
  3. if the dependency already exists, nothing happens (no error, no journal entry).
- `tracker.unblock(task_id, by_id)` removes a dependency and returns the task. `NotFound` for unknown ids as above; if `task_id` is not blocked by `by_id`, `ValidationError("task <task_id> is not blocked by task <by_id>")`.
- `tracker.blockers_of(task_id)` -> sorted list of the ids it depends on; `tracker.dependants_of(task_id)` -> sorted ids of the tasks that depend on it. Both raise `NotFound` for unknown ids.
- An *open blocker* is a blocker whose status is `open`. `tracker.open_blockers(task_id)` returns the sorted ids of the open blockers of a task.
- `tracker.complete(task_id)`: after the existing checks (`NotFound`, already done), if the task has open blockers it raises `Blocked` (new, subclass of `TrackerError`, in `tracker/errors.py`). `Blocked` has attributes `task_id` and `blockers` (sorted ids of the open blockers) and the message `task <id> is blocked by open tasks: 1, 2` (ids ascending, joined with `, `). The task stays open.
- **Invariant: a done task never has an open blocker.** It is kept by `complete` (above) and by:
  - `tracker.reopen(task_id)`: after the existing checks it reopens the task **and every done task that depends on it, directly or transitively**. The whole cascade is one undo step (label `reopen #<task_id>`); the return value is the reopened task as before.
  - `tracker.block(task_id, by_id)`: after the checks listed above (including the no-op case), if `task_id` is done and `by_id` is open it raises `ValidationError` with the message `task <task_id> is done but task <by_id> is open`.
- `tracker.plan()` returns the open tasks in a valid work order: repeatedly take, among the open tasks whose open blockers have all been taken already, the one with the smallest `(priority, id)`; blockers that are done are ignored.
- `tracker.complete_many(ids)` completes several tasks atomically and returns the completed tasks in ascending id order. Duplicate ids are ignored; an empty `ids` raises `ValidationError("no tasks given")`. Checks, in this order, before anything changes: `NotFound` for the first unknown id in the order given; `ValidationError` (`task <id> is already done`) for the smallest id that is already done; then `Blocked` for the smallest id whose open blockers are not all inside `ids` (`blockers` = its open blockers that are *not* in `ids`, ascending). Blockers that are themselves in `ids` are fine, whatever order the ids are given in. If any check fails nothing changes and nothing is journalled. On success all the tasks become done as **one** undo step with the label `done #1, #2, #3` (ids ascending, `, ` separated; a single id gives `done #5`, same as `complete`). `complete(task_id)` behaves as before.
- `tracker.ready()` returns the open tasks that have no open blockers, ordered like `list_tasks` (priority, then id).
- `tracker.remove(task_id)` additionally removes `task_id` from the `blocked_by` of every task that depended on it.
- `tracker.summary()` gets a third key, `"blocked"`: the number of open tasks that have at least one open blocker (key order: `open`, `done`, `blocked`).
- `CycleError` and `Blocked` must be importable from `tracker`.

### Undo / redo
`block`, `unblock` and `remove` (including the dependency clean-up it does on other tasks) are each exactly one undo step, and `undo` / `redo` must restore / reapply all of their effects. Journal labels: `block #<task_id> by #<by_id>` and `unblock #<task_id> from #<by_id>`; `remove` keeps its existing label. A call that raises, or the no-op `block` of an existing dependency, leaves no journal entry and does not clear the redo stack.

### Persistence
- The file format becomes **version 2**: every task has `"blocked_by": [sorted ids]`. `to_json()` writes `"version": 2`.
- Version 0 and version 1 files must still load (through the existing migration chain); their tasks get `blocked_by == []`.
- Loading a file (any version) whose `blocked_by` references an id that is not in the file, or whose dependencies contain a cycle (including a self reference), or in which a done task has an open blocker, raises `StorageError`.
- Dependencies survive a `to_json()` / `from_json()` round trip; the undo history of a loaded tracker is empty.

### Text interface
- `block <id> by <id>` -> `task #3 is now blocked by #1` (also when the dependency already existed). `unblock <id> from <id>` -> `task #3 is no longer blocked by #1`. Anything other than exactly three words with the literal `by` / `from` in the middle gives `error: usage: block <id> by <id>` / `error: usage: unblock <id> from <id>`. Ids may be written `3` or `#3` as for other commands. Errors from the tracker appear as `error: <message>` as for all commands.
- `reopen <id>` prints `reopened #<id>`, or `reopened #<id> (also reopened #2, #5)` (ascending ids) when the cascade reopened other tasks.
- `plan` prints `tracker.plan()` as numbered lines `1. <task line>`, `2. <task line>`, ... (task lines as in `ls`, so blocked-by suffixes appear as usual) or `(no tasks)`.
- `done <id> [<id> ...]` (the usage line shown for a wrong argument count is `error: usage: done <id> [<id> ...]`, up to 64 ids) uses `complete_many` and prints `completed #1, #2, #3` (ids ascending; a single id prints `completed #1`, as before).
- `ready` lists `tracker.ready()` in the same format as `ls` (`(no tasks)` when empty).
- `summary` prints `open: <n>, done: <n>, blocked: <n>`.
- Task lines (`ls`, `ready`) get a suffix after the tags when the task has open blockers: ` (blocked by #1, #2)` (open blockers only, ascending). No suffix otherwise.
- `show <id>` gets two extra lines, placed after the `tags:` line and before `notes:`: `blocked by: #1 (done), #2 (open)` (all blockers, ascending, each with its current status; line omitted when there are none) and `blocks: #5, #6` (all dependants, ascending; omitted when there are none).
