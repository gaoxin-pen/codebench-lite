import heapq


def _graph(deps):
    names = set(deps)
    for reqs in deps.values():
        names.update(reqs)
    prereq = {n: set() for n in names}
    for t, reqs in deps.items():
        prereq[t].update(reqs)
    return names, prereq


def build_order(deps):
    names, prereq = _graph(deps)
    dependents = {n: [] for n in names}
    missing = {}
    for n in names:
        missing[n] = len(prereq[n])
        for p in prereq[n]:
            dependents[p].append(n)
    heap = [n for n in names if missing[n] == 0]
    heapq.heapify(heap)
    out = []
    while heap:
        n = heapq.heappop(heap)
        out.append(n)
        for d in dependents[n]:
            missing[d] -= 1
            if missing[d] == 0:
                heapq.heappush(heap, d)
    if len(out) != len(names):
        raise ValueError("cycle")
    return out


def affected_by(deps, changed):
    names, prereq = _graph(deps)
    if changed not in names:
        raise ValueError("unknown name")
    seen = {changed}
    grew = True
    while grew:
        grew = False
        for n in names:
            if n not in seen and prereq[n] & seen:
                seen.add(n)
                grew = True
    return sorted(seen)
