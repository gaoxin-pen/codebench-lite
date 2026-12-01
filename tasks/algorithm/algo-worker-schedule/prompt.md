Implement `schedule(tasks, workers, memory)` in `scheduler.py`: a deterministic simulation of a job runner that executes tasks with dependencies on a fixed number of workers, with optional mutual-exclusion locks and a shared memory budget.

`tasks` is a dict mapping a task id (string) to a dict with these keys: `"duration"` (int `>= 0`, required), `"deps"` (list of task ids that must have **completed** first, default `[]`; duplicates are allowed and count once), `"priority"` (int, default `0`; smaller number = more urgent), `"lock"` (a string or `None`, default `None`), `"mem"` (int `>= 0`, default `0`: memory the task holds while running), `"release"` (int `>= 0`, default `0`: the task cannot start before this time). `workers` is an int `>= 1`, numbered `0 .. workers-1`; `memory` is an int `>= 0`, the total memory budget.

Return a dict `{task_id: (start, worker)}` containing every task. Raise `ValueError` if `workers < 1`, a duration is negative or not an int, `memory` is negative or not an int, a task's `mem` is negative, not an int, or larger than `memory`, a `release` is negative or not an int, a dependency names an unknown task, or the dependencies contain a cycle (including a task depending on itself). `tasks` must not be modified.

## Simulation rules

A task *runs* on a worker from its start time `t` until `t + duration`. At the moment its end time is reached the task is *complete*: its worker is free again, its lock (if any) is released, its memory is returned, and tasks depending on it may become *ready* (a task is ready once all its deps are complete **and** `t >= release`). A task needs one free worker. A task with a lock can start only if no *running* task currently holds the same lock; tasks with `lock=None` never conflict. A task can also start only if the `mem` of all running tasks plus its own `mem` is `<= memory`. A ready task that satisfies the lock and memory conditions is called *startable*.

Time starts at `t = 0`. At each time `t`, repeat the following until nothing more can happen at `t`:

1. Complete every running task whose end time is `<= t` (this releases workers, locks and memory and may make more tasks ready).
2. If there is at least one free worker, choose among the *startable* ready tasks the one with the smallest `(priority, task_id)` (priority first, then the task id compared as ordinary Python strings). If there is none, stop. Otherwise start that single task now (at `t`) on the **lowest-numbered free worker**, record `(t, worker)`, and go back to step 1.

Step 1 also makes ready every task whose deps are complete and whose `release <= t`. Step 1 runs again after every single start, so a task with `duration == 0` completes immediately at the same `t`: its worker and lock are free again and its dependents become ready at `t`. The next choice in step 2 always considers all currently ready tasks, including newly released ones.

When nothing more can happen at `t`, advance `t` to the smallest value greater than `t` among (a) the end times of running tasks and (b) the `release` times of not-yet-started tasks whose deps are all complete, and repeat. (A task whose release time has passed while its deps were incomplete becomes ready the moment its last dep completes.) For valid input every task eventually starts.

Tasks that are blocked by a lock or by memory do not block lower-priority tasks: the next startable ready task is chosen instead (a big task may therefore wait while smaller, lower-priority tasks keep starting). A blocked task is reconsidered whenever a task completes. Tasks that are not yet ready (unfinished deps or a release time in the future) are never considered.

## Example

`tasks = {"a": {"duration": 3}, "b": {"duration": 2, "deps": ["a"]}, "c": {"duration": 1}}`, `workers = 2`, `memory = 0` (all `mem` are 0): at t=0 the ready tasks are `a`, `c` (priorities equal, id order): `a` starts on worker 0, `c` on worker 1. `c` completes at t=1; nothing is ready. At t=3 `a` completes, `b` starts on worker 0 (lowest free). Result: `{"a": (0, 0), "c": (0, 1), "b": (3, 0)}`.

## Size

Up to 30 000 tasks, up to 64 workers and up to 10 distinct locks. The tests include large inputs (many tasks blocked on a lock or on memory at the same time, long dependency chains and wide fan-outs, and many zero-duration tasks); solutions that rescan all ready tasks for every start are far too slow.

Memory example: `memory = 10`, tasks `big` (duration 4, priority 0, mem 8), `s1` and `s2` (duration 1, priority 1, mem 3 each), `tiny` (duration 1, priority 2, mem 2), 3 workers. At t=0 `big` starts on worker 0 (8 used). `s1` needs 3 (8+3 > 10): not startable; `s2` likewise; `tiny` fits (8+2 = 10) and starts on worker 1. At t=1 `tiny` completes; `s1` is still not startable. At t=4 `big` completes: `s1` on worker 0 and `s2` on worker 1 start (3+3 <= 10). Result `{"big": (0, 0), "tiny": (0, 1), "s1": (4, 0), "s2": (4, 1)}`.
