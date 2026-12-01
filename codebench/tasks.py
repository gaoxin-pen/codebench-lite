"""Task loading and validation.

A task lives in ``tasks/<category>/<id>/`` and contains:

- ``task.json``  metadata (id, category, difficulty, title, editable, timeout_s)
- ``prompt.md``  instructions shown to the model
- ``starter/``   files shown to the model (optional for pure algorithm tasks)
- ``reference/`` reference versions of every editable file (never shown)
- ``tests/``     hidden unittest files (never shown)
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

CATEGORIES = ("algorithm", "bugfix", "feature")
DIFFICULTIES = ("easy", "medium", "hard", "expert")
REQUIRED_KEYS = ("id", "category", "difficulty", "title", "editable", "timeout_s")


@dataclass(frozen=True)
class Task:
    id: str
    category: str
    difficulty: str
    title: str
    editable: tuple
    timeout_s: int
    root: Path

    @property
    def prompt(self) -> str:
        return (self.root / "prompt.md").read_text(encoding="utf-8")

    def starter_files(self) -> dict:
        return read_tree(self.root / "starter")

    def reference_files(self) -> dict:
        return read_tree(self.root / "reference")

    def test_files(self) -> dict:
        return read_tree(self.root / "tests", prefix="tests")


def read_tree(base: Path, prefix: str = "") -> dict:
    """Return {relative_posix_path: text} for every file under ``base``."""
    out = {}
    if not base.is_dir():
        return out
    for path in sorted(base.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or path.name == ".DS_Store":
            continue
        rel = path.relative_to(base).as_posix()
        out[f"{prefix}/{rel}" if prefix else rel] = path.read_text(encoding="utf-8")
    return out


def load_task(task_json: Path) -> Task:
    meta = json.loads(task_json.read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED_KEYS if k not in meta]
    if missing:
        raise ValueError(f"{task_json}: missing keys {missing}")
    return Task(
        id=meta["id"],
        category=meta["category"],
        difficulty=meta["difficulty"],
        title=meta["title"],
        editable=tuple(meta["editable"]),
        timeout_s=int(meta["timeout_s"]),
        root=task_json.parent,
    )


def load_tasks(tasks_dir: Path, only=None) -> list:
    tasks = [load_task(p) for p in sorted(Path(tasks_dir).rglob("task.json"))]
    if only:
        wanted = set(only)
        tasks = [t for t in tasks if t.id in wanted or t.category in wanted or t.difficulty in wanted]
    return tasks


def validate_task(task: Task) -> list:
    """Static checks that do not need to execute anything."""
    problems = []
    if task.root.name != task.id:
        problems.append(f"directory name {task.root.name!r} != id {task.id!r}")
    if task.category not in CATEGORIES:
        problems.append(f"unknown category {task.category!r}")
    elif task.root.parent.name != task.category:
        problems.append(f"task sits under {task.root.parent.name!r}, category says {task.category!r}")
    if task.difficulty not in DIFFICULTIES:
        problems.append(f"unknown difficulty {task.difficulty!r}")
    if not (task.root / "prompt.md").is_file():
        problems.append("missing prompt.md")
    if not task.editable:
        problems.append("editable is empty")
    reference = task.reference_files()
    for path in task.editable:
        if path.startswith(("/", "tests/")) or ".." in Path(path).parts:
            problems.append(f"editable path not allowed: {path}")
        if path not in reference:
            problems.append(f"reference/{path} missing")
    extra = sorted(set(reference) - set(task.editable))
    if extra:
        problems.append(f"reference has non-editable files: {extra}")
    if not any(Path(p).name.startswith("test") for p in task.test_files()):
        problems.append("no tests/test_*.py")
    if not 1 <= task.timeout_s <= 120:
        problems.append(f"timeout_s out of range: {task.timeout_s}")
    return problems


def taskset_digest(tasks) -> str:
    """Stable hash of every task file, recorded with each run."""
    h = hashlib.sha256()
    for task in sorted(tasks, key=lambda t: t.id):
        for path in sorted(p for p in task.root.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
            h.update(path.relative_to(task.root.parent.parent).as_posix().encode())
            h.update(b"\0")
            h.update(path.read_bytes())
            h.update(b"\0")
    return h.hexdigest()[:16]
