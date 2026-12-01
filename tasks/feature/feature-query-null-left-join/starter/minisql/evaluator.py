"""Expression evaluation over a joined row (and, for aggregates, a group of rows)."""

from __future__ import annotations

from . import ast
from .errors import ExecError


def is_true(value):
    """WHERE / ON keep a row when this returns True."""
    return bool(value)


def _type_name(v):
    return "integer" if isinstance(v, int) else type(v).__name__


def compare(op, a, b):
    if isinstance(a, str) != isinstance(b, str):
        raise ExecError(f"cannot compare {_type_name(a)} with {_type_name(b)}")
    if op == "=":
        return a == b
    if op == "!=":
        return a != b
    if op == "<":
        return a < b
    if op == "<=":
        return a <= b
    if op == ">":
        return a > b
    return a >= b


def arithmetic(op, a, b):
    if isinstance(a, str) or isinstance(b, str):
        raise ExecError(f"operator {op!r} needs integer operands")
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if b == 0:
        raise ExecError("division by zero")
    q = abs(a) // abs(b)  # truncates toward zero
    return q if (a >= 0) == (b >= 0) else -q


def aggregate(node, group):
    if node.arg is None:  # COUNT(*)
        return len(group)
    values = [evaluate(node.arg, row) for row in group]
    if node.func == "COUNT":
        return len(values)
    if not values:
        return None
    if node.func == "SUM":
        return sum(values)
    if node.func == "MIN":
        return min(values)
    if node.func == "MAX":
        return max(values)
    return sum(values) / len(values)


def evaluate(expr, row, group=None):
    if isinstance(expr, ast.Literal):
        return expr.value
    if isinstance(expr, ast.Slot):
        return row[expr.index]
    if isinstance(expr, ast.Unary):
        value = evaluate(expr.operand, row, group)
        if expr.op == "NOT":
            return not is_true(value)
        if isinstance(value, str):
            raise ExecError("unary '-' needs an integer operand")
        return -value
    if isinstance(expr, ast.Binary):
        left = evaluate(expr.left, row, group)
        right = evaluate(expr.right, row, group)
        if expr.op == "AND":
            return is_true(left) and is_true(right)
        if expr.op == "OR":
            return is_true(left) or is_true(right)
        if expr.op in ("=", "!=", "<", "<=", ">", ">="):
            return compare(expr.op, left, right)
        return arithmetic(expr.op, left, right)
    if isinstance(expr, ast.Agg):
        if group is None:
            raise ExecError("aggregate used outside an aggregated query")
        return aggregate(expr, group)
    raise ExecError(f"cannot evaluate {expr!r}")
