def apply_edits(text, edits):
    items = []
    for s, e, rep in edits:
        if not (0 <= s <= e <= len(text)):
            raise ValueError("bad range")
        items.append((s, e, rep))
    items.sort(key=lambda t: (t[0], t[1]))  # stable
    out = []
    pos = 0
    for s, e, rep in items:
        if s < pos:
            raise ValueError("overlapping edits")
        out.append(text[pos:s])
        out.append(rep)
        pos = e
    out.append(text[pos:])
    return "".join(out)
