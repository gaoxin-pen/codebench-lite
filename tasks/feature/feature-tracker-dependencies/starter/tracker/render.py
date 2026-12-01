"""Text rendering of tasks. Output formats are part of the public contract."""

from __future__ import annotations


def task_line(task, tracker=None):
    """One line: ``#3 [ ] p2 Write docs @a @b`` (``[x]`` when done)."""
    box = "x" if task.status == "done" else " "
    line = f"#{task.id} [{box}] p{task.priority} {task.title}"
    for tag in task.tags:
        line += f" @{tag}"
    return line


def task_detail(task, tracker=None):
    lines = [
        f"#{task.id} {task.title}",
        f"status: {task.status}",
        f"priority: {task.priority}",
        "tags: " + (", ".join(task.tags) if task.tags else "-"),
    ]
    if task.notes:
        lines.append(f"notes: {task.notes}")
    return "\n".join(lines)


def task_list(tasks, tracker=None):
    if not tasks:
        return "(no tasks)"
    return "\n".join(task_line(t, tracker) for t in tasks)
