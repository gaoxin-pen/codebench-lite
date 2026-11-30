class Issue:
    """An issue. `priority` is an int, `status` a string such as "open"."""

    def __init__(self, id, title, priority, status):
        self.id = id
        self.title = title
        self.priority = priority
        self.status = status


class IssueStore:
    """In-memory issues with auto-incrementing ids starting at 1."""

    def __init__(self):
        self._issues = {}
        self._next = 1

    def add(self, title, priority=0, status="open"):
        issue = Issue(self._next, title, priority, status)
        self._issues[issue.id] = issue
        self._next += 1
        return issue

    def get(self, id):
        return self._issues[id]

    def delete(self, id):
        del self._issues[id]

    def set_priority(self, id, priority):
        self._issues[id].priority = priority

    def set_status(self, id, status):
        self._issues[id].status = status

    def list(self, status=None):
        """All issues (optionally only those with `status`) ordered by priority
        descending, then id ascending."""
        items = [i for i in self._issues.values() if status is None or i.status == status]
        items.sort(key=lambda i: (-i.priority, i.id))
        return items
