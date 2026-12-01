"""Versioned JSON persistence.

A saved file is a JSON object with an integer ``version``.  Old files must stay
readable forever: ``loads`` upgrades them one version at a time through
``MIGRATIONS`` (``MIGRATIONS[n]`` turns a version-n document into version n+1).

Version history
  0  (no "version" key) {"tasks": [{"id", "name", "done", "prio", "tags": "a,b"}]}
  1  {"version": 1, "next_id", "tasks": [{"id", "title", "priority", "tags": [..],
      "status", "notes"}]}
  2  like 1, every task also has "blocked_by": [ids of tasks that must be done first]
"""

from __future__ import annotations

import json

from .errors import StorageError
from .model import MAX_PRIORITY, MIN_PRIORITY, STATUSES

FORMAT_VERSION = 2


def _migrate_0_to_1(doc):
    tasks = []
    for old in doc.get("tasks", []):
        tags = [t for t in str(old.get("tags", "")).split(",") if t.strip()]
        tasks.append({
            "id": old["id"],
            "title": old["name"],
            "priority": old.get("prio", 3),
            "tags": sorted({t.strip().lower() for t in tags}),
            "status": "done" if old.get("done") else "open",
            "notes": "",
        })
    next_id = max([t["id"] for t in tasks], default=0) + 1
    return {"version": 1, "next_id": next_id, "tasks": tasks}


def _migrate_1_to_2(doc):
    tasks = [dict(t, blocked_by=[]) for t in doc["tasks"]]
    return {"version": 2, "next_id": doc["next_id"], "tasks": tasks}


MIGRATIONS = {0: _migrate_0_to_1, 1: _migrate_1_to_2}


def dumps(next_id, tasks):
    """Serialise (next_id, [task dict]) to text."""
    doc = {"version": FORMAT_VERSION, "next_id": next_id, "tasks": sorted(tasks, key=lambda t: t["id"])}
    return json.dumps(doc, indent=2, sort_keys=True)


def _validate(doc):
    seen = set()
    for task in doc["tasks"]:
        for key in ("id", "title", "priority", "tags", "status"):
            if key not in task:
                raise StorageError(f"task is missing {key!r}")
        if not isinstance(task["id"], int) or task["id"] in seen:
            raise StorageError(f"bad or duplicate task id: {task['id']!r}")
        seen.add(task["id"])
        if task["status"] not in STATUSES:
            raise StorageError(f"task {task['id']} has unknown status {task['status']!r}")
        if not MIN_PRIORITY <= task["priority"] <= MAX_PRIORITY:
            raise StorageError(f"task {task['id']} has invalid priority")
    graph = {}
    for task in doc["tasks"]:
        deps = task["blocked_by"]
        if not isinstance(deps, list):
            raise StorageError(f"task {task['id']} has invalid blocked_by")
        for dep in deps:
            if dep not in seen:
                raise StorageError(f"task {task['id']} is blocked by unknown task {dep}")
        graph[task["id"]] = sorted(set(deps))
    status = {t["id"]: t["status"] for t in doc["tasks"]}
    for task in doc["tasks"]:
        if task["status"] == "done" and any(status[d] == "open" for d in task["blocked_by"]):
            raise StorageError(f"task {task['id']} is done but has an open blocker")
    state = {}

    def visit(node):
        state[node] = 1
        for nxt in graph[node]:
            if state.get(nxt) == 1 or (nxt not in state and visit(nxt)):
                return True
        state[node] = 2
        return False

    if any(n not in state and visit(n) for n in graph):
        raise StorageError("dependency cycle in saved file")
    if doc["next_id"] <= max(seen, default=0):
        raise StorageError("next_id must be greater than every task id")


def loads(text):
    """Parse text and return (next_id, [task dict]) in the current format."""
    try:
        doc = json.loads(text)
    except ValueError as exc:
        raise StorageError(f"not valid JSON: {exc}") from None
    if not isinstance(doc, dict):
        raise StorageError("document must be an object")
    version = doc.get("version", 0)
    if not isinstance(version, int) or version < 0 or version > FORMAT_VERSION:
        raise StorageError(f"unsupported format version: {version!r}")
    while version < FORMAT_VERSION:
        doc = MIGRATIONS[version](doc)
        version += 1
    _validate(doc)
    return doc["next_id"], doc["tasks"]
