from fractions import Fraction


def _flat(total, items):
    items = list(items)
    n = len(items)
    sum_lo = sum(lo for _, lo, _ in items)
    sum_hi = sum(hi for _, _, hi in items)
    if sum_lo > total or sum_hi < total:
        raise ValueError("infeasible")
    if n == 0:
        return []

    events = []
    for w, lo, hi in items:
        events.append((Fraction(lo, w), 0, w, lo))
        events.append((Fraction(hi, w), 1, w, hi))
    events.sort(key=lambda e: e[0])

    S = 0
    C = sum_lo
    lam = Fraction(0)
    i = 0
    m = len(events)
    found = False
    while i < m:
        g = events[i][0]
        if C + S * g >= total:
            lam = g if S == 0 else Fraction(total - C, S)
            found = True
            break
        while i < m and events[i][0] == g:
            _, kind, w, v = events[i]
            if kind == 0:
                S += w
                C -= v
            else:
                S -= w
                C += v
            i += 1
        lam = g
    P, Q = lam.numerator, lam.denominator

    floors = []
    rems = []
    for idx, (w, lo, hi) in enumerate(items):
        num = w * P
        if num <= lo * Q:
            floors.append(lo)
        elif num >= hi * Q:
            floors.append(hi)
        else:
            f, r = divmod(num, Q)
            floors.append(f)
            if r:
                rems.append((-r, idx))
    k = total - sum(floors)
    rems.sort()
    out = floors
    for _, idx in rems[:k]:
        out[idx] += 1
    return out


def _effective(node):
    """Return (w, lo_eff, hi_eff, child_nodes_or_None, child_effs)."""
    if len(node) == 3:
        w, lo, hi = node
        if w <= 0 or lo < 0 or lo > hi:
            raise ValueError("bad item")
        return (w, lo, hi, None)
    w, lo, hi, children = node
    if w <= 0 or lo < 0 or lo > hi:
        raise ValueError("bad item")
    effs = [_effective(c) for c in children]
    lo_e = max(lo, sum(e[1] for e in effs))
    hi_e = min(hi, sum(e[2] for e in effs))
    if lo_e > hi_e:
        raise ValueError("infeasible group")
    return (w, lo_e, hi_e, effs)


def _distribute(total, effs):
    amounts = _flat(total, [(e[0], e[1], e[2]) for e in effs])
    out = []
    for amt, e in zip(amounts, effs):
        out.append(amt if e[3] is None else _distribute(amt, e[3]))
    return out


def allocate(total, items):
    if total < 0:
        raise ValueError("negative total")
    effs = [_effective(n) for n in items]
    return _distribute(total, effs)
