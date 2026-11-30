def _parse_segment(seg):
    toks = []
    i = 0
    n = len(seg)
    while i < n:
        c = seg[i]
        if c == "\\":
            if i + 1 >= n:
                raise ValueError("trailing backslash")
            toks.append(("lit", seg[i + 1]))
            i += 2
        elif c == "*":
            if not toks or toks[-1][0] != "star":
                toks.append(("star",))
            i += 1
        elif c == "?":
            toks.append(("any",))
            i += 1
        elif c == "[":
            i += 1
            neg = False
            if i < n and seg[i] == "!":
                neg = True
                i += 1
            items = []
            first = True
            while True:
                if i >= n:
                    raise ValueError("unterminated set")
                c = seg[i]
                if c == "]" and not first:
                    i += 1
                    break
                first = False
                if c == "\\":
                    if i + 1 >= n:
                        raise ValueError("trailing backslash")
                    c = seg[i + 1]
                    i += 2
                else:
                    i += 1
                if i + 1 < n and seg[i] == "-" and seg[i + 1] != "]":
                    j = i + 1
                    hi = seg[j]
                    if hi == "\\":
                        if j + 1 >= n:
                            raise ValueError("trailing backslash")
                        hi = seg[j + 1]
                        j += 2
                    else:
                        j += 1
                    if c > hi:
                        raise ValueError("bad range")
                    items.append((c, hi))
                    i = j
                else:
                    items.append((c, c))
            toks.append(("set", neg, items))
        else:
            toks.append(("lit", c))
            i += 1
    return toks


def _seg_match(toks, s):
    memo = {}

    def f(ti, si):
        key = (ti, si)
        if key in memo:
            return memo[key]
        if ti == len(toks):
            r = si == len(s)
        else:
            t = toks[ti]
            if t[0] == "star":
                r = f(ti + 1, si) or (si < len(s) and f(ti, si + 1))
            elif si >= len(s):
                r = False
            elif t[0] == "any":
                r = f(ti + 1, si + 1)
            elif t[0] == "lit":
                r = t[1] == s[si] and f(ti + 1, si + 1)
            else:
                inside = any(lo <= s[si] <= hi for lo, hi in t[2])
                r = (inside != t[1]) and f(ti + 1, si + 1)
        memo[key] = r
        return r

    return f(0, 0)


def glob_match(pattern, path):
    psegs = pattern.split("/")
    parsed = [None if seg == "**" else _parse_segment(seg) for seg in psegs]
    ssegs = path.split("/")
    memo = {}

    def f(i, j):
        key = (i, j)
        if key in memo:
            return memo[key]
        if i == len(parsed):
            r = j == len(ssegs)
        elif parsed[i] is None:
            r = f(i + 1, j) or (j < len(ssegs) and f(i, j + 1))
        elif j >= len(ssegs):
            r = False
        else:
            r = _seg_match(parsed[i], ssegs[j]) and f(i + 1, j + 1)
        memo[key] = r
        return r

    return f(0, 0)
