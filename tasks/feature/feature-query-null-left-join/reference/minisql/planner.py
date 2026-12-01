"""Planner: resolves names, validates grouping and decides where WHERE conjuncts run.

Joined rows are flat tuples: the columns of the first table, then those of the
second one, and so on (``Source.offset`` is where a table's columns start).

Logical semantics (the executor must produce exactly this result):
  1. start with the rows of the first table;
  2. for every JOIN in order, combine the rows so far with the joined table
     using the ON predicate;
  3. keep the rows for which WHERE holds -- WHERE is logically evaluated
     AFTER all joins;
  4. group / aggregate, project, sort, apply LIMIT.
Moving a WHERE conjunct below the joins ("pushdown", see ``_pushable``) is only an
optimisation and must never change the result.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Optional

from . import ast
from .errors import ExecError


@dataclass
class Source:
    alias: str
    table: Any
    offset: int
    kind: Optional[str] = None  # None for the first table, else the join kind
    on: Any = None  # bound ON expression (full-row slots)
    filter: Any = None  # pushed-down WHERE conjunct(s), slots relative to this table

    @property
    def ncols(self):
        return len(self.table.columns)


@dataclass
class OrderKey:
    item: Optional[int]  # index of a select item (alias reference) or None
    expr: Any
    desc: bool


@dataclass
class Plan:
    sources: List[Source]
    where: Any
    names: List[str]
    exprs: List[Any]
    aggregated: bool
    group_slots: List[int]
    having: Any = None
    order: List[OrderKey] = field(default_factory=list)
    limit: Optional[int] = None


# -- expression helpers ------------------------------------------------------

def _children(expr):
    if isinstance(expr, (ast.Unary, ast.IsNull)):
        return [expr.operand]
    if isinstance(expr, ast.Binary):
        return [expr.left, expr.right]
    if isinstance(expr, ast.InList):
        return [expr.operand, *expr.items]
    if isinstance(expr, ast.Coalesce):
        return list(expr.args)
    if isinstance(expr, ast.Agg):
        return [] if expr.arg is None else [expr.arg]
    return []


def contains_agg(expr):
    return isinstance(expr, ast.Agg) or any(contains_agg(c) for c in _children(expr))


def slots_of(expr):
    if isinstance(expr, ast.Slot):
        return {expr.index}
    out = set()
    for child in _children(expr):
        out |= slots_of(child)
    return out


def map_slots(expr, fn):
    if isinstance(expr, ast.Slot):
        return fn(expr)
    if isinstance(expr, ast.Unary):
        return ast.Unary(expr.op, map_slots(expr.operand, fn))
    if isinstance(expr, ast.IsNull):
        return ast.IsNull(map_slots(expr.operand, fn), expr.negated)
    if isinstance(expr, ast.Binary):
        return ast.Binary(expr.op, map_slots(expr.left, fn), map_slots(expr.right, fn))
    if isinstance(expr, ast.InList):
        return ast.InList(map_slots(expr.operand, fn), tuple(map_slots(i, fn) for i in expr.items), expr.negated)
    if isinstance(expr, ast.Coalesce):
        return ast.Coalesce(tuple(map_slots(a, fn) for a in expr.args))
    if isinstance(expr, ast.Agg):
        return ast.Agg(expr.func, None if expr.arg is None else map_slots(expr.arg, fn))
    return expr


def split_and(expr):
    if isinstance(expr, ast.Binary) and expr.op == "AND":
        return split_and(expr.left) + split_and(expr.right)
    return [expr]


def join_and(parts):
    node = parts[0]
    for part in parts[1:]:
        node = ast.Binary("AND", node, part)
    return node


# -- binding ---------------------------------------------------------------------

def _resolve(col, sources):
    if col.table is not None:
        for src in sources:
            if src.alias == col.table:
                idx = src.table.index_of(col.name)
                if idx < 0:
                    raise ExecError(f"no such column: {col.table}.{col.name}")
                return ast.Slot(src.offset + idx, col.name)
        raise ExecError(f"no such table: {col.table!r}")
    found = []
    for src in sources:
        idx = src.table.index_of(col.name)
        if idx >= 0:
            found.append(src.offset + idx)
    if not found:
        raise ExecError(f"no such column: {col.name}")
    if len(found) > 1:
        raise ExecError(f"ambiguous column: {col.name}")
    return ast.Slot(found[0], col.name)


def bind(expr, sources):
    if isinstance(expr, ast.Column):
        return _resolve(expr, sources)
    if isinstance(expr, ast.Unary):
        return ast.Unary(expr.op, bind(expr.operand, sources))
    if isinstance(expr, ast.IsNull):
        return ast.IsNull(bind(expr.operand, sources), expr.negated)
    if isinstance(expr, ast.Binary):
        return ast.Binary(expr.op, bind(expr.left, sources), bind(expr.right, sources))
    if isinstance(expr, ast.InList):
        return ast.InList(bind(expr.operand, sources), tuple(bind(i, sources) for i in expr.items), expr.negated)
    if isinstance(expr, ast.Coalesce):
        return ast.Coalesce(tuple(bind(a, sources) for a in expr.args))
    if isinstance(expr, ast.Agg):
        return ast.Agg(expr.func, None if expr.arg is None else bind(expr.arg, sources))
    return expr


def _default_name(expr):
    if isinstance(expr, ast.Column):
        return expr.name
    if isinstance(expr, ast.Agg):
        return expr.func.lower()
    if isinstance(expr, ast.Coalesce):
        return "coalesce"
    return "?column?"


def _check_grouped(expr, group_slots):
    if isinstance(expr, ast.Agg):
        if expr.arg is not None and contains_agg(expr.arg):
            raise ExecError("aggregate functions cannot be nested")
        return
    if isinstance(expr, ast.Slot) and expr.index not in group_slots:
        raise ExecError(f"column {expr.name!r} must appear in GROUP BY")
    for child in _children(expr):
        _check_grouped(child, group_slots)


def _pushable(sources, k):
    """May a WHERE conjunct that only mentions source ``k`` be applied to that
    source's rows before the joins?  Only if that cannot change the result."""
    # Rows of the nullable side of a LEFT JOIN are produced by the join itself
    # (null-extension), so a predicate such as ``b.x IS NULL`` must see them.
    return k == 0 or sources[k].kind == "INNER"


# -- entry point ---------------------------------------------------------------------

def plan(select, db):
    sources = []

    def add(table_name, alias, kind, on_ast):
        table = db.table(table_name)
        alias = alias or table.name
        if any(s.alias == alias for s in sources):
            raise ExecError(f"duplicate table alias {alias!r}")
        offset = sum(s.ncols for s in sources)
        src = Source(alias, table, offset, kind)
        sources.append(src)
        if on_ast is not None:
            src.on = bind(on_ast, sources)
            if contains_agg(src.on):
                raise ExecError("aggregate functions are not allowed in ON")

    add(select.table, select.alias, None, None)
    for join in select.joins:
        add(join.table, join.alias, join.kind, join.on)

    where = None
    if select.where is not None:
        bound = bind(select.where, sources)
        if contains_agg(bound):
            raise ExecError("aggregate functions are not allowed in WHERE")
        residual = []
        pushed = {}
        for conjunct in split_and(bound):
            used = {k for k, s in enumerate(sources) for i in slots_of(conjunct)
                    if s.offset <= i < s.offset + s.ncols}
            if len(used) == 1:
                k = next(iter(used))
                if _pushable(sources, k):
                    off = sources[k].offset
                    pushed.setdefault(k, []).append(map_slots(conjunct, lambda s, off=off: ast.Slot(s.index - off, s.name)))
                    continue
            residual.append(conjunct)
        for k, parts in pushed.items():
            sources[k].filter = join_and(parts)
        where = join_and(residual) if residual else None

    if select.items is None:
        names, exprs = [], []
        for src in sources:
            for j, col in enumerate(src.table.columns):
                names.append(col)
                exprs.append(ast.Slot(src.offset + j, col))
    else:
        names = [it.alias or _default_name(it.expr) for it in select.items]
        exprs = [bind(it.expr, sources) for it in select.items]

    group_slots = [_resolve(c, sources).index for c in select.group_by]
    order = []
    aliases = {it.alias: i for i, it in enumerate(select.items or []) if it.alias}
    for oi in select.order_by:
        if isinstance(oi.expr, ast.Column) and oi.expr.table is None and oi.expr.name in aliases:
            order.append(OrderKey(aliases[oi.expr.name], None, oi.desc))
        else:
            order.append(OrderKey(None, bind(oi.expr, sources), oi.desc))

    having = bind(select.having, sources) if select.having is not None else None
    aggregated = bool(group_slots) or having is not None or any(contains_agg(e) for e in exprs) \
        or any(o.expr is not None and contains_agg(o.expr) for o in order)
    if aggregated:
        for e in exprs:
            _check_grouped(e, group_slots)
        for o in order:
            if o.expr is not None:
                _check_grouped(o.expr, group_slots)
        if having is not None:
            _check_grouped(having, group_slots)
    return Plan(sources, where, names, exprs, aggregated, group_slots, having, order, select.limit)
