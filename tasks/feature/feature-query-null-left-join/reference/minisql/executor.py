"""Executes a Plan against the in-memory tables."""

from __future__ import annotations

from .catalog import Result
from .errors import ExecError
from .evaluator import evaluate, is_true


def _scan(src):
    rows = [tuple(r) for r in src.table.rows]
    if src.filter is not None:
        rows = [r for r in rows if is_true(evaluate(src.filter, r))]
    return rows


def _join(left_rows, src):
    right_rows = _scan(src)
    out = []
    for left in left_rows:
        matched = False
        for right in right_rows:
            combined = left + right
            if is_true(evaluate(src.on, combined)):
                out.append(combined)
                matched = True
        if not matched and src.kind == "LEFT":
            out.append(left + (None,) * src.ncols)
    return out


def _sort(entries, order):
    """entries: list of (values, keys). Stable multi-key sort."""
    for i in range(len(order) - 1, -1, -1):
        try:
            entries.sort(key=lambda e: (e[1][i] is not None, e[1][i]), reverse=order[i].desc)
        except TypeError:
            raise ExecError("cannot compare values of different types in ORDER BY") from None
    return entries


def run(plan):
    rows = _scan(plan.sources[0])
    for src in plan.sources[1:]:
        rows = _join(rows, src)
    if plan.where is not None:
        rows = [r for r in rows if is_true(evaluate(plan.where, r))]

    entries = []
    if plan.aggregated:
        groups = {}
        for row in rows:
            groups.setdefault(tuple(row[i] for i in plan.group_slots), []).append(row)
        if not groups and not plan.group_slots:
            groups[()] = []
        contexts = [(grp[0] if grp else None, grp) for grp in groups.values()]
    else:
        contexts = [(row, None) for row in rows]

    if plan.having is not None:
        contexts = [(row, group) for row, group in contexts if is_true(evaluate(plan.having, row, group))]

    for row, group in contexts:
        values = tuple(evaluate(e, row, group) for e in plan.exprs)
        keys = [values[o.item] if o.item is not None else evaluate(o.expr, row, group) for o in plan.order]
        entries.append((values, keys))

    if plan.order:
        _sort(entries, plan.order)
    out = [values for values, _ in entries]
    if plan.limit is not None:
        out = out[:plan.limit]
    return Result(plan.names, out)
