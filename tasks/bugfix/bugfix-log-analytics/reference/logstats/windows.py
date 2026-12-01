"""Tumbling time windows."""


def window_start(ts, size, origin=0):
    """Start of the window containing ``ts``.

    Windows are the half-open ranges ``[origin + k*size, origin + (k+1)*size)``
    for every integer ``k`` (also negative: ``ts`` may be before ``origin``).
    """
    return origin + (ts - origin) // size * size


def count_by_window(events, size, origin=0):
    """``{window_start: number_of_events}`` in ascending order.

    Windows without events between the first and the last non-empty window
    are included with count 0. No events -> empty dict.
    """
    counts = {}
    for e in events:
        start = window_start(e.ts, size, origin)
        counts[start] = counts.get(start, 0) + 1
    if not counts:
        return {}
    first, last = min(counts), max(counts)
    return {s: counts.get(s, 0) for s in range(first, last + 1, size)}


def sliding_counts(events, size, step, origin=0):
    """Overlapping windows ``[s, s + size)`` as ``[(s, count), ...]``.

    The first ``s`` is ``window_start(min_ts, step, origin)`` and ``s`` then
    grows by ``step`` for as long as ``s <= max_ts`` (so the window that
    contains the last event is included). No events -> ``[]``.
    """
    stamps = sorted(e.ts for e in events)
    if not stamps:
        return []
    out = []
    s = window_start(stamps[0], step, origin)
    while s <= stamps[-1]:
        out.append((s, sum(1 for t in stamps if s <= t < s + size)))
        s += step
    return out
