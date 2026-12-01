"""Text command interface: ``run_command(tracker, "add 'Write docs' p=2")``.

Every command returns a string; a TrackerError never escapes, it becomes
``error: <message>``.  Commands are registered with ``@command`` and need
nothing else (``help`` and the usage check are generated from the registry).
"""

from __future__ import annotations

import shlex

from .errors import TrackerError, ValidationError
from .render import task_detail, task_line, task_list

COMMANDS = {}


def command(name, usage, min_args=0, max_args=None):
    def register(func):
        COMMANDS[name] = (func, usage, min_args, max_args if max_args is not None else min_args)
        return func
    return register


def _id(text):
    try:
        return int(text.lstrip("#"))
    except ValueError:
        raise ValidationError(f"not a task id: {text}") from None


def _options(args, allowed):
    """Split ``key=value`` words from positional words."""
    positional, opts = [], {}
    for word in args:
        key, sep, value = word.partition("=")
        if sep and key in allowed:
            opts[key] = value
        else:
            positional.append(word)
    return positional, opts


@command("add", "add <title> [p=<1-5>] [tags=a,b]", 1, 3)
def _add(tracker, args):
    positional, opts = _options(args, ("p", "tags"))
    if len(positional) != 1:
        raise ValidationError("usage: add <title> [p=<1-5>] [tags=a,b]")
    priority = int(opts["p"]) if opts.get("p", "").isdigit() else (3 if "p" not in opts else opts["p"])
    tags = [t for t in opts.get("tags", "").split(",") if t]
    return f"added #{tracker.add(positional[0], priority, tags).id}"


@command("done", "done <id> [<id> ...]", 1, 64)
def _done(tracker, args):
    tasks = tracker.complete_many([_id(a) for a in args])
    return "completed " + ", ".join(f"#{t.id}" for t in tasks)


@command("reopen", "reopen <id>", 1)
def _reopen(tracker, args):
    before = {t.id for t in tracker.list_tasks(status="open")}
    task = tracker.reopen(_id(args[0]))
    also = sorted({t.id for t in tracker.list_tasks(status="open")} - before - {task.id})
    if also:
        return f"reopened #{task.id} (also reopened " + ", ".join(f"#{i}" for i in also) + ")"
    return f"reopened #{task.id}"


@command("rm", "rm <id>", 1)
def _rm(tracker, args):
    tid = _id(args[0])
    tracker.remove(tid)
    return f"removed #{tid}"


@command("ls", "ls [status=open|done] [tag=<tag>]", 0, 2)
def _ls(tracker, args):
    positional, opts = _options(args, ("status", "tag"))
    if positional:
        raise ValidationError("usage: ls [status=open|done] [tag=<tag>]")
    return task_list(tracker.list_tasks(opts.get("status"), opts.get("tag")), tracker)


@command("show", "show <id>", 1)
def _show(tracker, args):
    return task_detail(tracker.get(_id(args[0])), tracker)


@command("summary", "summary")
def _summary(tracker, args):
    counts = tracker.summary()
    return ", ".join(f"{k}: {counts[k]}" for k in ("open", "done", "blocked"))


@command("block", "block <id> by <id>", 3)
def _block(tracker, args):
    if args[1] != "by":
        raise ValidationError("usage: block <id> by <id>")
    task_id, by_id = _id(args[0]), _id(args[2])
    tracker.block(task_id, by_id)
    return f"task #{task_id} is now blocked by #{by_id}"


@command("unblock", "unblock <id> from <id>", 3)
def _unblock(tracker, args):
    if args[1] != "from":
        raise ValidationError("usage: unblock <id> from <id>")
    task_id, by_id = _id(args[0]), _id(args[2])
    tracker.unblock(task_id, by_id)
    return f"task #{task_id} is no longer blocked by #{by_id}"


@command("plan", "plan")
def _plan(tracker, args):
    order = tracker.plan()
    if not order:
        return "(no tasks)"
    return "\n".join(f"{n}. {task_line(t, tracker)}" for n, t in enumerate(order, 1))


@command("ready", "ready")
def _ready(tracker, args):
    return task_list(tracker.ready(), tracker)


@command("undo", "undo")
def _undo(tracker, args):
    return f"undid: {tracker.undo()}"


@command("redo", "redo")
def _redo(tracker, args):
    return f"redid: {tracker.redo()}"


@command("help", "help")
def _help(tracker, args):
    return "\n".join(COMMANDS[name][1] for name in sorted(COMMANDS))


def run_command(tracker, line):
    try:
        words = shlex.split(line)
    except ValueError as exc:
        return f"error: {exc}"
    if not words:
        return "error: empty command"
    name, args = words[0], words[1:]
    entry = COMMANDS.get(name)
    if entry is None:
        return f"error: unknown command: {name}"
    func, usage, lo, hi = entry
    if not lo <= len(args) <= hi:
        return f"error: usage: {usage}"
    try:
        return func(tracker, args)
    except TrackerError as exc:
        return f"error: {exc}"
