SPECIAL = set("\\.|*+?(){}")


def _parse(p):
    pos = 0
    n = len(p)

    def parse_alt(depth):
        nonlocal pos
        branches = [parse_concat(depth)]
        while pos < n and p[pos] == "|":
            pos += 1
            branches.append(parse_concat(depth))
        return ("alt", branches) if len(branches) > 1 else branches[0]

    def parse_count():
        nonlocal pos
        start = pos
        while pos < n and "0" <= p[pos] <= "9":
            pos += 1
        if pos == start:
            raise ValueError("bad count")
        v = int(p[start:pos])
        if v > 100:
            raise ValueError("count too large")
        return v

    def parse_concat(depth):
        nonlocal pos
        items = []
        while pos < n:
            c = p[pos]
            if c == "|":
                break
            if c == ")":
                if depth == 0:
                    raise ValueError("unmatched )")
                break
            if c in "*+?{":
                raise ValueError("nothing to repeat")
            if c == "}":
                raise ValueError("stray }")
            if c == "(":
                pos += 1
                node = parse_alt(depth + 1)
                if pos >= n or p[pos] != ")":
                    raise ValueError("unmatched (")
                pos += 1
            elif c == ".":
                pos += 1
                node = ("any",)
            elif c == "\\":
                if pos + 1 >= n:
                    raise ValueError("trailing backslash")
                node = ("lit", p[pos + 1])
                pos += 2
            else:
                node = ("lit", c)
                pos += 1
            while pos < n and p[pos] in "*+?{":
                q = p[pos]
                pos += 1
                if q == "*":
                    lo, hi = 0, None
                elif q == "+":
                    lo, hi = 1, None
                elif q == "?":
                    lo, hi = 0, 1
                else:
                    lo = parse_count()
                    hi = lo
                    if pos < n and p[pos] == ",":
                        pos += 1
                        if pos < n and p[pos] == "}":
                            hi = None
                        else:
                            hi = parse_count()
                    if pos >= n or p[pos] != "}":
                        raise ValueError("bad quantifier")
                    pos += 1
                    if hi is not None and lo > hi:
                        raise ValueError("m > n")
                node = ("rep", node, lo, hi)
            items.append(node)
        return ("cat", items)

    tree = parse_alt(0)
    if pos != n:
        raise ValueError("unmatched )")
    return tree


class _NFA:
    def __init__(self):
        self.eps = []
        self.trans = []  # per state: None or (kind, char, target)

    def new(self):
        self.eps.append([])
        self.trans.append(None)
        return len(self.eps) - 1


def _build(nfa, node):
    """Return (entry, exit) states for node."""
    kind = node[0]
    if kind in ("lit", "any"):
        a, b = nfa.new(), nfa.new()
        nfa.trans[a] = (kind, node[1] if kind == "lit" else None, b)
        return a, b
    if kind == "cat":
        a = nfa.new()
        cur = a
        for it in node[1]:
            s, e = _build(nfa, it)
            nfa.eps[cur].append(s)
            cur = e
        return a, cur
    if kind == "alt":
        a, b = nfa.new(), nfa.new()
        for br in node[1]:
            s, e = _build(nfa, br)
            nfa.eps[a].append(s)
            nfa.eps[e].append(b)
        return a, b
    _, sub, lo, hi = node
    a = nfa.new()
    cur = a
    for _ in range(lo):
        s, e = _build(nfa, sub)
        nfa.eps[cur].append(s)
        cur = e
    if hi is None:
        s, e = _build(nfa, sub)
        loop = nfa.new()
        nfa.eps[cur].append(loop)
        nfa.eps[loop].append(s)
        nfa.eps[e].append(loop)
        cur = loop
    else:
        end = nfa.new()
        nfa.eps[cur].append(end)
        for _ in range(hi - lo):
            s, e = _build(nfa, sub)
            nfa.eps[cur].append(s)
            nfa.eps[e].append(end)
            cur = e
        cur = end
    return a, cur


def full_match(pattern, text):
    tree = _parse(pattern)
    nfa = _NFA()
    start, accept = _build(nfa, tree)
    eps, trans = nfa.eps, nfa.trans

    def closure(states):
        seen = set(states)
        stack = list(states)
        while stack:
            s = stack.pop()
            for t in eps[s]:
                if t not in seen:
                    seen.add(t)
                    stack.append(t)
        return seen

    cur = closure([start])
    for ch in text:
        nxt = []
        for s in cur:
            tr = trans[s]
            if tr is not None and (tr[0] == "any" or tr[1] == ch):
                nxt.append(tr[2])
        if not nxt:
            return False
        cur = closure(nxt)
    return accept in cur
