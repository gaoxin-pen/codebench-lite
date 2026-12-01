"""The Tracker: task store with an undo/redo journal.

Journal invariant
-----------------
Every mutating operation runs inside ``with self._change(label) as ch`` and must
call ``ch.touch(*ids)`` for **every** task it creates, modifies or deletes
*before* changing it.  The journal stores a snapshot of each touched task before
and after the operation (``None`` for "does not exist") plus ``next_id``;
``undo``/``redo`` simply restore those snapshots.  A task that is changed
without being touched is silently not undone.  If the body raises, all touched
tasks are restored and nothing is journalled.  An operation that changes nothing
leaves no journal entry.
"""

from __future__ import annotations

import copy
from contextlib import contextmanager

from . import storage
from .errors import Blocked, CycleError, NotFound, ValidationError
from .model import Task, normalize_priority, normalize_tags, normalize_title


class _Change:
    def __init__(self, tracker, label):
        self.tracker = tracker
        self.label = label
        self.before = {}
        self.before_next_id = tracker._next_id

    def touch(self, *ids):
        for tid in ids:
            if tid not in self.before:
                task = self.tracker._tasks.get(tid)
                self.before[tid] = task.to_dict() if task else None

    def _after(self):
        return {tid: (self.tracker._tasks[tid].to_dict() if tid in self.tracker._tasks else None)
                for tid in self.before}

    def abort(self):
        self.tracker._restore(self.before, self.before_next_id)

    def entry(self):
        after = self._after()
        if after == self.before and self.tracker._next_id == self.before_next_id:
            return None
        return {"label": self.label, "before": copy.deepcopy(self.before), "after": after,
                "next_before": self.before_next_id, "next_after": self.tracker._next_id}


class Tracker:
    def __init__(self):
        self._tasks = {}
        self._next_id = 1
        self._undo = []
        self._redo = []

    # -- journal ---------------------------------------------------------
    @contextmanager
    def _change(self, label):
        change = _Change(self, label)
        try:
            yield change
        except BaseException:
            change.abort()
            raise
        entry = change.entry()
        if entry is not None:
            self._undo.append(entry)
            self._redo.clear()

    def _restore(self, snapshots, next_id):
        for tid, snap in snapshots.items():
            if snap is None:
                self._tasks.pop(tid, None)
            else:
                self._tasks[tid] = Task.from_dict(copy.deepcopy(snap))
        self._next_id = next_id

    def undo(self):
        """Undo the latest change; returns its label."""
        if not self._undo:
            raise ValidationError("nothing to undo")
        entry = self._undo.pop()
        self._restore(entry["before"], entry["next_before"])
        self._redo.append(entry)
        return entry["label"]

    def redo(self):
        if not self._redo:
            raise ValidationError("nothing to redo")
        entry = self._redo.pop()
        self._restore(entry["after"], entry["next_after"])
        self._undo.append(entry)
        return entry["label"]

    # -- reading ---------------------------------------------------------
    def get(self, task_id):
        try:
            return self._tasks[task_id]
        except KeyError:
            raise NotFound(f"no such task: {task_id}") from None

    def list_tasks(self, status=None, tag=None):
        """Tasks ordered by (priority, id), optionally filtered."""
        out = [t for t in self._tasks.values()
               if (status is None or t.status == status) and (tag is None or tag.lower() in t.tags)]
        return sorted(out, key=lambda t: (t.priority, t.id))

    def summary(self):
        counts = {"open": 0, "done": 0, "blocked": 0}
        for task in self._tasks.values():
            counts[task.status] += 1
            if task.status == "open" and self.open_blockers(task.id):
                counts["blocked"] += 1
        return counts

    def plan(self):
        """Open tasks in a valid work order: repeatedly take, among the open tasks
        whose open blockers are all taken already, the one with the smallest (priority, id)."""
        remaining = {t.id: t for t in self._tasks.values() if t.status == "open"}
        taken, order = set(), []
        while remaining:
            ready = [t for t in remaining.values()
                     if all(b in taken or self._tasks[b].status == "done" for b in t.blocked_by)]
            pick = min(ready, key=lambda t: (t.priority, t.id))
            order.append(pick)
            taken.add(pick.id)
            del remaining[pick.id]
        return order

    def blockers_of(self, task_id):
        return sorted(self.get(task_id).blocked_by)

    def dependants_of(self, task_id):
        self.get(task_id)
        return sorted(t.id for t in self._tasks.values() if task_id in t.blocked_by)

    def open_blockers(self, task_id):
        return [b for b in self.blockers_of(task_id) if self._tasks[b].status == "open"]

    def ready(self):
        """Open tasks without open blockers, ordered like list_tasks."""
        return [t for t in self.list_tasks(status="open") if not self.open_blockers(t.id)]

    # -- writing ---------------------------------------------------------
    def add(self, title, priority=3, tags=(), notes=""):
        title, priority, tags = normalize_title(title), normalize_priority(priority), normalize_tags(tags)
        with self._change("add #%d" % self._next_id) as ch:
            tid = self._next_id
            ch.touch(tid)
            self._next_id += 1
            self._tasks[tid] = Task(tid, title, priority, tags, "open", notes)
        return self._tasks[tid]

    def edit(self, task_id, title=None, priority=None, tags=None, notes=None):
        task = self.get(task_id)
        new = {}
        if title is not None:
            new["title"] = normalize_title(title)
        if priority is not None:
            new["priority"] = normalize_priority(priority)
        if tags is not None:
            new["tags"] = normalize_tags(tags)
        if notes is not None:
            new["notes"] = notes
        with self._change(f"edit #{task_id}") as ch:
            ch.touch(task_id)
            for key, value in new.items():
                setattr(task, key, value)
        return task

    def complete(self, task_id):
        task = self.get(task_id)
        if task.status == "done":
            raise ValidationError(f"task {task_id} is already done")
        pending = self.open_blockers(task_id)
        if pending:
            raise Blocked(task_id, pending)
        with self._change(f"done #{task_id}") as ch:
            ch.touch(task_id)
            task.status = "done"
        return task

    def complete_many(self, ids):
        """Complete several tasks atomically (one undo step); see the feature description."""
        wanted = []
        for tid in ids:
            self.get(tid)
            if tid not in wanted:
                wanted.append(tid)
        if not wanted:
            raise ValidationError("no tasks given")
        chosen = sorted(wanted)
        for tid in chosen:
            if self._tasks[tid].status == "done":
                raise ValidationError(f"task {tid} is already done")
        for tid in chosen:
            outside = [b for b in self.open_blockers(tid) if b not in wanted]
            if outside:
                raise Blocked(tid, outside)
        with self._change("done " + ", ".join(f"#{t}" for t in chosen)) as ch:
            ch.touch(*chosen)
            for tid in chosen:
                self._tasks[tid].status = "done"
        return [self._tasks[t] for t in chosen]

    def reopen(self, task_id):
        task = self.get(task_id)
        if task.status == "open":
            raise ValidationError(f"task {task_id} is already open")
        cascade, queue = [], [task_id]
        while queue:
            for dep in self.dependants_of(queue.pop()):
                if self._tasks[dep].status == "done" and dep not in cascade:
                    cascade.append(dep)
                    queue.append(dep)
        with self._change(f"reopen #{task_id}") as ch:
            ch.touch(task_id, *cascade)
            task.status = "open"
            for dep in cascade:
                self._tasks[dep].status = "open"
        return task

    def remove(self, task_id):
        self.get(task_id)
        dependants = self.dependants_of(task_id)
        with self._change(f"remove #{task_id}") as ch:
            ch.touch(task_id, *dependants)
            del self._tasks[task_id]
            for dep in dependants:
                self._tasks[dep].blocked_by.remove(task_id)

    def _depends_on(self, start, target):
        """True if ``start`` depends on ``target`` directly or transitively."""
        seen, stack = set(), [start]
        while stack:
            node = stack.pop()
            if node == target:
                return True
            if node not in seen:
                seen.add(node)
                stack.extend(self._tasks[node].blocked_by)
        return False

    def block(self, task_id, by_id):
        """Make ``task_id`` depend on ``by_id``."""
        task = self.get(task_id)
        self.get(by_id)
        if by_id in task.blocked_by and by_id != task_id:
            return task
        if self._depends_on(by_id, task_id):
            raise CycleError(f"blocking task {task_id} by task {by_id} would create a dependency cycle")
        if task.status == "done" and self._tasks[by_id].status == "open":
            raise ValidationError(f"task {task_id} is done but task {by_id} is open")
        with self._change(f"block #{task_id} by #{by_id}") as ch:
            ch.touch(task_id)
            task.blocked_by = sorted(task.blocked_by + [by_id])
        return task

    def unblock(self, task_id, by_id):
        task = self.get(task_id)
        self.get(by_id)
        if by_id not in task.blocked_by:
            raise ValidationError(f"task {task_id} is not blocked by task {by_id}")
        with self._change(f"unblock #{task_id} from #{by_id}") as ch:
            ch.touch(task_id)
            task.blocked_by = [b for b in task.blocked_by if b != by_id]
        return task

    # -- persistence -----------------------------------------------------
    def to_json(self):
        return storage.dumps(self._next_id, [t.to_dict() for t in self._tasks.values()])

    @classmethod
    def from_json(cls, text):
        """Load a tracker; its undo history starts empty."""
        next_id, tasks = storage.loads(text)
        tracker = cls()
        tracker._next_id = next_id
        for data in tasks:
            task = Task.from_dict(data)
            tracker._tasks[task.id] = task
        return tracker
