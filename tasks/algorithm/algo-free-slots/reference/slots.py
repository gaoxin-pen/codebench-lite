def common_free(busy, day_start, day_end, min_len):
    if min_len < 1:
        raise ValueError("min_len must be >= 1")
    ivs = []
    for person in busy:
        for s, e in person:
            if s > e:
                raise ValueError("bad interval")
            ivs.append((s, e))
    if day_start >= day_end:
        return []
    merged = []
    for s, e in sorted(ivs):
        s, e = max(s, day_start), min(e, day_end)
        if s >= e:
            continue
        if merged and s <= merged[-1][1]:
            if e > merged[-1][1]:
                merged[-1][1] = e
        else:
            merged.append([s, e])
    out = []
    cur = day_start
    for s, e in merged:
        if s - cur >= min_len:
            out.append((cur, s))
        cur = max(cur, e)
    if day_end - cur >= min_len:
        out.append((cur, day_end))
    return out
