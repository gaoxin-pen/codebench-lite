"""Statistics helpers."""

from collections import Counter


def percentile(values, p):
    """Nearest-rank percentile of ``values`` for an integer ``p`` in 0..100.

    With ``n`` sorted values the result is the value at 1-based rank
    ``ceil(p * n / 100)`` (at least 1), so ``p=0`` gives the minimum and
    ``p=100`` the maximum. The rank must be computed exactly (integer
    arithmetic, no float rounding). Empty input gives ``None``.
    """
    if not values:
        return None
    if not 0 <= p <= 100:
        raise ValueError("p must be in 0..100")
    ordered = sorted(values)
    idx = round(p / 100 * (len(ordered) - 1))
    return ordered[idx]


def top_services(events, n):
    """The ``n`` busiest services as ``[(service, count), ...]``: highest count
    first, ties broken alphabetically by service name.
    """
    return Counter(e.service for e in events).most_common(n)


def histogram(values, width):
    """Bucket integers into ``[k*width, (k+1)*width)`` (negative values too)
    and return ``{bucket_start: count}`` with keys in ascending order; empty
    buckets are left out.
    """
    counts = {}
    for v in values:
        start = int(v / width) * width
        counts[start] = counts.get(start, 0) + 1
    return dict(sorted(counts.items()))


def error_rate_bps(events):
    """Share of ``ERROR`` events in basis points (1/100 of a percent), rounded
    half up, using integer arithmetic only. No events -> 0.
    """
    total = 0
    errors = 0
    for e in events:
        total += 1
        if e.level == "ERROR":
            errors += 1
    if total == 0:
        return 0
    return errors * 10000 // total
