import heapq


def min_cost(grid, turn_cost):
    if turn_cost < 0 or not grid:
        raise ValueError("bad arguments")
    w = len(grid[0])
    start = end = None
    for r, row in enumerate(grid):
        if len(row) != w:
            raise ValueError("ragged grid")
        for c, ch in enumerate(row):
            if ch == "S":
                if start is not None:
                    raise ValueError("two starts")
                start = (r, c)
            elif ch == "E":
                if end is not None:
                    raise ValueError("two ends")
                end = (r, c)
            elif ch not in ".#":
                raise ValueError("bad char")
    if start is None or end is None:
        raise ValueError("missing S or E")
    dirs = [(-1, 0), (0, 1), (1, 0), (0, -1)]
    best = {}
    heap = []
    for d in range(4):
        best[(start, d)] = 0
        heap.append((0, start[0], start[1], d))
    heapq.heapify(heap)
    while heap:
        cost, r, c, d = heapq.heappop(heap)
        if best.get(((r, c), d), 1 << 60) < cost:
            continue
        if (r, c) == end:
            return cost
        for nd, (dr, dc) in enumerate(dirs):
            nr, nc = r + dr, c + dc
            if not (0 <= nr < len(grid) and 0 <= nc < w) or grid[nr][nc] == "#":
                continue
            turns = (nd - d) % 4
            if turns == 3:
                turns = 1
            ncost = cost + 1 + turns * turn_cost
            if ncost < best.get(((nr, nc), nd), 1 << 60):
                best[((nr, nc), nd)] = ncost
                heapq.heappush(heap, (ncost, nr, nc, nd))
    return -1
