import re
from fractions import Fraction

from .errors import ParseError
from .quantity import Quantity

TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([A-Za-z]+)|([-+*/()]))")


def tokenize(text):
    tokens = []
    pos = 0
    text = text.rstrip()
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise ParseError("bad character at %d" % pos)
        pos = m.end()
        if m.group(1) is not None:
            tokens.append(("num", Fraction(m.group(1))))
        elif m.group(2) is not None:
            tokens.append(("word", m.group(2)))
        else:
            tokens.append(("op", m.group(3)))
    return tokens


class _Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else (None, None)

    def take(self):
        tok = self.peek()
        self.pos += 1
        return tok

    def expr(self):
        left = self.term()
        while self.peek()[0] == "op" and self.peek()[1] in "+-":
            op = self.take()[1]
            right = self.term()
            left = left.add(right) if op == "+" else left.sub(right)
        return left

    def term(self):
        left = self.primary()
        while self.peek()[0] == "op" and self.peek()[1] in "*/":
            op = self.take()[1]
            right = self.primary()
            left = left.mul(right) if op == "*" else left.div(right)
        return left

    def primary(self):
        kind, val = self.take()
        if kind == "num":
            nkind, nval = self.peek()
            if nkind == "word" and nval != "in":
                self.take()
                return Quantity(val, nval)
            return Quantity(val, None)
        if kind == "op" and val == "(":
            inner = self.expr()
            if self.take() != ("op", ")"):
                raise ParseError("expected ')'")
            return inner
        raise ParseError("unexpected token %r" % (val,))


def evaluate(text):
    """Evaluate an arithmetic expression over quantities, optionally `... in <unit>`."""
    p = _Parser(tokenize(text))
    result = p.expr()
    if p.peek() == ("word", "in"):
        p.take()
        kind, unit = p.take()
        if kind != "word":
            raise ParseError("expected a unit after 'in'")
        result = result.to(unit)
    if p.pos < len(p.tokens):
        raise ParseError("unexpected token %r" % (p.peek()[1],))
    return result
