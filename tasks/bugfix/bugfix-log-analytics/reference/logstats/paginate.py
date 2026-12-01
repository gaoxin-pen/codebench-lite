"""Cursor pagination over events.

Events are ordered by ``(ts, seq)``. The cursor is the ``(ts, seq)`` pair of
the last event of the previous page; a page contains the next ``limit`` events
strictly after the cursor in that order (the first page has ``cursor=None``).
Many events can share one timestamp, also across a page boundary: none may be
skipped or repeated. ``next_cursor`` is ``None`` on the last page, i.e. when no
event follows the page.
"""


def paginate(events, limit, cursor=None):
    if limit < 1:
        raise ValueError("limit must be >= 1")
    ordered = sorted(events, key=lambda e: (e.ts, e.seq))
    if cursor is not None:
        ordered = [e for e in ordered if (e.ts, e.seq) > tuple(cursor)]
    page = ordered[:limit]
    next_cursor = None
    if len(ordered) > limit:
        last = page[-1]
        next_cursor = (last.ts, last.seq)
    return page, next_cursor
