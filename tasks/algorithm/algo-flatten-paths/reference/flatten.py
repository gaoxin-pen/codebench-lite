def flatten(obj):
    out = {}

    def walk(node, path):
        if isinstance(node, dict) and node:
            for k, v in node.items():
                if not isinstance(k, str) or not k or any(c in k for c in ".[]"):
                    raise ValueError("bad key %r" % (k,))
                walk(v, k if not path else path + "." + k)
        elif isinstance(node, list) and node:
            for i, v in enumerate(node):
                walk(v, "%s[%d]" % (path, i))
        else:
            out[path] = node

    def check(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if not isinstance(k, str) or not k or any(c in k for c in ".[]"):
                    raise ValueError("bad key %r" % (k,))
                check(v)
        elif isinstance(node, list):
            for v in node:
                check(v)

    check(obj)
    walk(obj, "")
    return out


def _parse(path):
    toks = []
    i = 0
    n = len(path)
    first = True
    while i < n:
        c = path[i]
        if c == "[":
            j = path.find("]", i)
            if j == -1:
                raise ValueError("unclosed [")
            digits = path[i + 1:j]
            if not digits or not digits.isascii() or not digits.isdigit() or (len(digits) > 1 and digits[0] == "0"):
                raise ValueError("bad index")
            toks.append(int(digits))
            i = j + 1
        else:
            if c == ".":
                if first:
                    raise ValueError("leading dot")
                i += 1
            elif not first:
                raise ValueError("missing separator")
            j = i
            while j < n and path[j] not in ".[]":
                j += 1
            if j == i:
                raise ValueError("empty key")
            toks.append(path[i:j])
            i = j
        first = False
    return toks


def _build(items):
    if any(not t for t, _ in items):
        if len(items) != 1:
            raise ValueError("leaf conflicts with deeper path")
        return items[0][1]
    groups = {}
    for t, v in items:
        groups.setdefault(t[0], []).append((t[1:], v))
    kinds = {type(k) for k in groups}
    if len(kinds) != 1:
        raise ValueError("mixed dict/list")
    if kinds == {str}:
        return {k: _build(g) for k, g in groups.items()}
    if sorted(groups) != list(range(len(groups))):
        raise ValueError("gaps in list indices")
    return [_build(groups[i]) for i in range(len(groups))]


def unflatten(flat):
    if not flat:
        return {}
    items = [(_parse(p) if p != "" else [], v) for p, v in flat.items()]
    return _build(items)
