import heapq

INF = float("inf")


class _MinTree:
    """Min segment tree over fixed positions; find the leftmost position with value <= cap."""

    def __init__(self, n):
        size = 1
        while size < max(n, 1):
            size *= 2
        self.size = size
        self.t = [INF] * (2 * size)

    def set(self, i, v):
        i += self.size
        t = self.t
        t[i] = v
        i >>= 1
        while i:
            a, b = t[2 * i], t[2 * i + 1]
            t[i] = a if a < b else b
            i >>= 1

    def find(self, cap):
        t = self.t
        if t[1] > cap:
            return -1
        i = 1
        while i < self.size:
            i = 2 * i if t[2 * i] <= cap else 2 * i + 1
        return i - self.size


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def schedule(tasks, workers, memory):
    if not _is_int(workers) or workers < 1:
        raise ValueError("workers")
    if not _is_int(memory) or memory < 0:
        raise ValueError("memory")
    info = {}
    for tid, spec in tasks.items():
        d = spec["duration"]
        m = spec.get("mem", 0)
        if not _is_int(d) or d < 0:
            raise ValueError("duration")
        if not _is_int(m) or m < 0 or m > memory:
            raise ValueError("mem")
        rel = spec.get("release", 0)
        if not _is_int(rel) or rel < 0:
            raise ValueError("release")
        info[tid] = (d, set(spec.get("deps", [])), spec.get("priority", 0), spec.get("lock"), m, rel)
    dependents = {tid: [] for tid in info}
    pending = {}
    for tid, (d, deps, p, lk, m, rel) in info.items():
        for dep in deps:
            if dep not in info:
                raise ValueError("unknown dependency")
            dependents[dep].append(tid)
        pending[tid] = len(deps)
    cnt = dict(pending)
    stack = [t for t, c in cnt.items() if c == 0]
    seen = 0
    while stack:
        t = stack.pop()
        seen += 1
        for u in dependents[t]:
            cnt[u] -= 1
            if cnt[u] == 0:
                stack.append(u)
    if seen != len(info):
        raise ValueError("cycle")

    groups = {}
    for tid, (d, deps, p, lk, m, rel) in info.items():
        groups.setdefault(lk, []).append(tid)
    pos = {}
    gtree = {}
    gtasks = {}
    for lk, members in groups.items():
        members.sort(key=lambda k: (info[k][2], k))
        gtasks[lk] = members
        gtree[lk] = _MinTree(len(members))
        for i, k in enumerate(members):
            pos[k] = i

    free_workers = list(range(workers))
    heapq.heapify(free_workers)
    running = []
    held = set()
    used = 0
    result = {}
    seq = 0

    releases = []  # heap of (release_time, tid) for tasks with all deps complete but not yet released

    def deps_done(u, now):
        rel = info[u][5]
        if rel <= now:
            gtree[info[u][3]].set(pos[u], info[u][4])
        else:
            heapq.heappush(releases, (rel, u))

    for tid, c in pending.items():
        if c == 0:
            deps_done(tid, 0)

    t = 0
    total = len(info)
    while len(result) < total:
        while True:
            while running and running[0][0] <= t:
                _, _, tid, w = heapq.heappop(running)
                heapq.heappush(free_workers, w)
                lk = info[tid][3]
                used -= info[tid][4]
                if lk is not None:
                    held.discard(lk)
                for u in dependents[tid]:
                    pending[u] -= 1
                    if pending[u] == 0:
                        deps_done(u, t)
            while releases and releases[0][0] <= t:
                _, u = heapq.heappop(releases)
                gtree[info[u][3]].set(pos[u], info[u][4])
            if not free_workers:
                break
            cap = memory - used
            best = None
            for lk, tree in gtree.items():
                if lk is not None and lk in held:
                    continue
                i = tree.find(cap)
                if i < 0:
                    continue
                k = gtasks[lk][i]
                key = (info[k][2], k)
                if best is None or key < best[0]:
                    best = (key, lk, i, k)
            if best is None:
                break
            _, lk, i, k = best
            gtree[lk].set(i, INF)
            w = heapq.heappop(free_workers)
            if lk is not None:
                held.add(lk)
            used += info[k][4]
            result[k] = (t, w)
            seq += 1
            heapq.heappush(running, (t + info[k][0], seq, k, w))
        nxt = []
        if running:
            nxt.append(running[0][0])
        if releases:
            nxt.append(releases[0][0])
        if not nxt:
            break
        t = min(nxt)
    return result
