"""All errors raised by the tracker derive from TrackerError.

The command layer (``commands.py``) turns every TrackerError into an
``error: <message>`` line, so messages are user facing.
"""


class TrackerError(Exception):
    """Base class."""


class NotFound(TrackerError):
    """An id does not exist."""


class ValidationError(TrackerError):
    """An argument is invalid or the operation is not allowed in this state."""


class StorageError(TrackerError):
    """A saved file cannot be read."""


class CycleError(TrackerError):
    """A dependency would make a task (transitively) depend on itself."""


class Blocked(TrackerError):
    """A task cannot be completed because some of its blockers are still open."""

    def __init__(self, task_id, blockers):
        self.task_id = task_id
        self.blockers = list(blockers)
        super().__init__(f"task {task_id} is blocked by open tasks: " + ", ".join(str(b) for b in self.blockers))
