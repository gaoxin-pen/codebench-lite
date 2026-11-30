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


def evaluate(text):
    """Evaluate `<number> <unit> (+|-) <number> <unit> ...` left to right.

    The result is in the unit of the first operand.
    """
    tokens = tokenize(text)
    pos = 0

    def term():
        nonlocal pos
        if pos + 1 >= len(tokens) or tokens[pos][0] != "num" or tokens[pos + 1][0] != "word":
            raise ParseError("expected '<number> <unit>'")
        q = Quantity(tokens[pos][1], tokens[pos + 1][1])
        pos += 2
        return q

    result = term()
    while pos < len(tokens):
        kind, op = tokens[pos]
        if kind != "op" or op not in "+-":
            raise ParseError("unexpected token %r" % (op,))
        pos += 1
        rhs = term()
        result = result.add(rhs) if op == "+" else result.sub(rhs)
    return result
