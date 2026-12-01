"""Small helpers for lazy iteration."""


def batched(iterable, n):
    """Yield lists of ``n`` consecutive items; the last list may be shorter.

    Every yielded list is a new list that the caller may keep or modify.
    ``n`` must be >= 1 (ValueError otherwise). Works for any iterable and
    consumes it lazily.
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    buf = []
    for item in iterable:
        buf.append(item)
        if len(buf) == n:
            yield buf
            buf.clear()
    if buf:
        yield buf
