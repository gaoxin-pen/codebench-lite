import re

from .errors import FormulaError

TOKEN = re.compile(r"\s*(?:(\d+)|([A-Z]+\d+)|([-+*()]))")


def parse(text):
    """Parse formula text (without the leading '=') into a tuple tree.

    Nodes: ("num", n), ("ref", name), ("neg", node), ("bin", op, left, right).
    Raises FormulaError on any syntax problem.
    """
    tokens = []
    pos = 0
    text = text.rstrip()
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise FormulaError("bad character at %d" % pos)
        pos = m.end()
        if m.group(1) is not None:
            tokens.append(("num", int(m.group(1))))
        elif m.group(2) is not None:
            tokens.append(("ref", m.group(2)))
        else:
            tokens.append(("op", m.group(3)))
    idx = [0]

    def peek():
        return tokens[idx[0]] if idx[0] < len(tokens) else (None, None)

    def take():
        tok = peek()
        idx[0] += 1
        return tok

    def expr():
        node = term()
        while peek() in (("op", "+"), ("op", "-")):
            op = take()[1]
            node = ("bin", op, node, term())
        return node

    def term():
        node = unary()
        while peek() == ("op", "*"):
            take()
            node = ("bin", "*", node, unary())
        return node

    def unary():
        if peek() == ("op", "-"):
            take()
            return ("neg", unary())
        return atom()

    def atom():
        kind, val = take()
        if kind in ("num", "ref"):
            return (kind, val)
        if (kind, val) == ("op", "("):
            node = expr()
            if take() != ("op", ")"):
                raise FormulaError("expected )")
            return node
        raise FormulaError("unexpected %r" % (val,))

    node = expr()
    if idx[0] != len(tokens):
        raise FormulaError("trailing input")
    return node


def refs(node):
    """Set of cell names referenced by a parsed formula."""
    kind = node[0]
    if kind == "ref":
        return {node[1]}
    if kind == "neg":
        return refs(node[1])
    if kind == "bin":
        return refs(node[2]) | refs(node[3])
    return set()


def evaluate(node, lookup):
    """Evaluate a parsed formula; `lookup(name)` returns a referenced cell's value."""
    kind = node[0]
    if kind == "num":
        return node[1]
    if kind == "ref":
        return lookup(node[1])
    if kind == "neg":
        return -evaluate(node[1], lookup)
    a, b = evaluate(node[2], lookup), evaluate(node[3], lookup)
    return a + b if node[1] == "+" else a - b if node[1] == "-" else a * b
