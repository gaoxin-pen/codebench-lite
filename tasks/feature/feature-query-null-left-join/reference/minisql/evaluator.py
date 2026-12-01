"""Expression evaluation over a joined row (and, for aggregates, a group of rows)."""

from __future__ import annotations

from . import ast
from .errors import ExecError


def is_true(value):
    """WHERE / ON keep a row when this returns True (NULL and False drop it)."""
    return value is not None and bool(value)


def _type_name(v):
    return "integer" if isinstance(v, int) else type(v).__name__


def compare(op, a, b):
    if a is None or b is None:
        return None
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
    if a is None or b is None:
        return None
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
    values = [v for v in (evaluate(node.arg, row) for row in group) if v is not None]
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
        if value is None:
            return None
        if expr.op == "NOT":
            return not value
        if isinstance(value, str):
            raise ExecError("unary '-' needs an integer operand")
        return -value
    if isinstance(expr, ast.Binary):
        left = evaluate(expr.left, row, group)
        right = evaluate(expr.right, row, group)
        if expr.op == "AND":
            if left is not None and not left or right is not None and not right:
                return False
            return None if left is None or right is None else True
        if expr.op == "OR":
            if left is not None and left or right is not None and right:
                return True
            return None if left is None or right is None else False
        if expr.op in ("=", "!=", "<", "<=", ">", ">="):
            return compare(expr.op, left, right)
        return arithmetic(expr.op, left, right)
    if isinstance(expr, ast.InList):
        left = evaluate(expr.operand, row, group)
        if left is None:
            return None
        found, saw_null = False, False
        for item in expr.items:
            value = evaluate(item, row, group)
            if value is None:
                saw_null = True
            elif compare("=", left, value):
                found = True
                break
        result = True if found else (None if saw_null else False)
        if result is None:
            return None
        return result != expr.negated
    if isinstance(expr, ast.Coalesce):
        for arg in expr.args:
            value = evaluate(arg, row, group)
            if value is not None:
                return value
        return None
    if isinstance(expr, ast.IsNull):
        return (evaluate(expr.operand, row, group) is None) != expr.negated
    if isinstance(expr, ast.Agg):
        if group is None:
            raise ExecError("aggregate used outside an aggregated query")
        return aggregate(expr, group)
    raise ExecError(f"cannot evaluate {expr!r}")
