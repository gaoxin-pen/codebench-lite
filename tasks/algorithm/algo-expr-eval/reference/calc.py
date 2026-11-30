def _tokenize(expr):
    toks = []
    i = 0
    n = len(expr)
    while i < n:
        ch = expr[i]
        if ch in " \t":
            i += 1
        elif ch in "0123456789":
            j = i
            while j < n and expr[j] in "0123456789":
                j += 1
            toks.append(("num", int(expr[i:j])))
            i = j
        elif ch in "+-*/%^()":
            toks.append((ch, None))
            i += 1
        else:
            raise ValueError("bad character %r" % ch)
    return toks


class _Parser:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self):
        return self.t[self.i][0] if self.i < len(self.t) else None

    def take(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    def expr(self):
        node = self.term()
        while self.peek() in ("+", "-"):
            op = self.take()[0]
            node = (op, node, self.term())
        return node

    def term(self):
        node = self.unary()
        while self.peek() in ("*", "/", "%"):
            op = self.take()[0]
            node = (op, node, self.unary())
        return node

    def unary(self):
        if self.peek() in ("+", "-"):
            op = self.take()[0]
            return ("neg" if op == "-" else "pos", self.unary())
        return self.power()

    def power(self):
        base = self.atom()
        if self.peek() == "^":
            self.take()
            return ("^", base, self.unary())
        return base

    def atom(self):
        k = self.peek()
        if k == "num":
            return ("num", self.take()[1])
        if k == "(":
            self.take()
            node = self.expr()
            if self.peek() != ")":
                raise ValueError("expected )")
            self.take()
            return node
        raise ValueError("unexpected token")


def _ev(node):
    k = node[0]
    if k == "num":
        return node[1]
    if k == "neg":
        return -_ev(node[1])
    if k == "pos":
        return _ev(node[1])
    a = _ev(node[1])
    b = _ev(node[2])
    if k == "+":
        return a + b
    if k == "-":
        return a - b
    if k == "*":
        return a * b
    if k in ("/", "%"):
        if b == 0:
            raise ZeroDivisionError("division by zero")
        q = abs(a) // abs(b)
        if (a < 0) != (b < 0):
            q = -q
        return q if k == "/" else a - q * b
    if b < 0:
        raise ValueError("negative exponent")
    return a ** b


def evaluate(expr):
    p = _Parser(_tokenize(expr))
    tree = p.expr()
    if p.i != len(p.t):
        raise ValueError("trailing tokens")
    return _ev(tree)
