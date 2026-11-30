from .pagination import Page, decode_cursor, encode_cursor


class Issue:
    """An issue. `priority` is an int, `status` a string such as "open"."""

    def __init__(self, id, title, priority, status):
        self.id = id
        self.title = title
        self.priority = priority
        self.status = status


def _pos(issue):
    return (-issue.priority, issue.id)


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
        items.sort(key=_pos)
        return items

    def page(self, limit, cursor=None, direction="forward", status=None):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("limit must be an int in 1..100")
        if direction not in ("forward", "backward"):
            raise ValueError("direction must be 'forward' or 'backward'")
        pos = None
        if cursor is not None:
            priority, id = decode_cursor(cursor)
            pos = (-priority, id)
        items = self.list(status)
        if direction == "forward":
            rest = items if pos is None else [i for i in items if _pos(i) > pos]
            chosen = rest[:limit]
        else:
            rest = items if pos is None else [i for i in items if _pos(i) < pos]
            chosen = rest[-limit:]
        if not chosen:
            return Page([], None, None)
        first, last = _pos(chosen[0]), _pos(chosen[-1])
        has_next = any(_pos(i) > last for i in items)
        has_prev = any(_pos(i) < first for i in items)
        return Page(
            chosen,
            encode_cursor(chosen[-1].priority, chosen[-1].id) if has_next else None,
            encode_cursor(chosen[0].priority, chosen[0].id) if has_prev else None,
        )
