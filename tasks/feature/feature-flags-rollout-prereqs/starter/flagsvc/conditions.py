"""Condition matching. A condition never raises: anything odd simply does not match."""

from __future__ import annotations


def _compare(op, actual, expected):
    try:
        if op == "eq":
            return actual == expected
        if op == "ne":
            return actual != expected
        if op == "in":
            return actual in expected
        if op == "not_in":
            return actual not in expected
        if op == "gt":
            return actual > expected
        if op == "ge":
            return actual >= expected
        if op == "lt":
            return actual < expected
        if op == "le":
            return actual <= expected
        if op == "starts_with":
            return actual.startswith(expected)
        if op == "ends_with":
            return actual.endswith(expected)
    except (TypeError, AttributeError):
        return False
    return False


def matches(cond, ctx, config):
    """True if ``ctx`` satisfies ``cond``.  A missing attribute never matches (not even ``ne``)."""
    if cond.segment is not None:
        return all(matches(c, ctx, config) for c in config.segments[cond.segment])
    actual = ctx.get(cond.attr)
    if actual is None:
        return False
    return _compare(cond.op, actual, cond.value)
