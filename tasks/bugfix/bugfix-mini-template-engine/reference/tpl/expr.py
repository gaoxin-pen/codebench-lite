"""Operands and ``{% if %}`` conditions.

Operands: a double-quoted string, an integer, ``True`` / ``False`` / ``None``
or a dotted variable path. A missing variable is falsy and compares equal to
``None``.

Condition grammar (lowest to highest precedence)::

    or_expr   := and_expr ("or" and_expr)*
    and_expr  := not_expr ("and" not_expr)*
    not_expr  := "not" not_expr | compare
    compare   := operand [("==" | "!=" | "in") operand]

so ``a or b and c`` means ``a or (b and c)`` and ``not a and b`` means
``(not a) and b``. Operators are separated from operands by whitespace.
"""

import re

from .context import MISSING
from .errors import TemplateSyntaxError

_TOKEN = re.compile(r'"[^"]*"|\S+')


def eval_operand(text, ctx):
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        return text[1:-1]
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if text in ("True", "False", "None"):
        return {"True": True, "False": False, "None": None}[text]
    value = ctx.resolve(text)
    return None if value is MISSING else value


def parse_condition(text):
    tokens = _TOKEN.findall(text)
    if not tokens:
        raise TemplateSyntaxError("empty condition")
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def take():
        nonlocal pos
        pos += 1
        return tokens[pos - 1]

    def parse_compare():
        left = take()
        if peek() in ("==", "!=", "in"):
            op = take()
            if peek() is None:
                raise TemplateSyntaxError("missing right operand")
            return ("cmp", op, left, take())
        return ("val", left)

    def parse_not():
        if peek() == "not":
            take()
            return ("not", parse_not())
        return parse_compare()

    def parse_and():
        node = parse_not()
        while peek() == "and":
            take()
            node = ("and", node, parse_not())
        return node

    def parse_or():
        node = parse_and()
        while peek() == "or":
            take()
            node = ("or", node, parse_and())
        return node

    tree = parse_or()
    if pos != len(tokens):
        raise TemplateSyntaxError("unexpected %r in condition" % tokens[pos])
    return tree


def eval_condition(tree, ctx):
    kind = tree[0]
    if kind == "val":
        return bool(eval_operand(tree[1], ctx))
    if kind == "not":
        return not eval_condition(tree[1], ctx)
    if kind == "and":
        return eval_condition(tree[1], ctx) and eval_condition(tree[2], ctx)
    if kind == "or":
        return eval_condition(tree[1], ctx) or eval_condition(tree[2], ctx)
    _, op, left, right = tree
    a, b = eval_operand(left, ctx), eval_operand(right, ctx)
    if op == "==":
        return a == b
    if op == "!=":
        return a != b
    try:
        return a in b
    except TypeError:
        return False
