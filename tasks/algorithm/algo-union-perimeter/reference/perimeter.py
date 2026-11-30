def _prepare(rects):
    rects = [tuple(r) for r in rects]
    for r in rects:
        if len(r) != 4 or not (r[0] < r[2] and r[1] < r[3]):
            raise ValueError("bad rectangle")
    xs = sorted({v for r in rects for v in (r[0], r[2])})
    ys = sorted({v for r in rects for v in (r[1], r[3])})
    xi = {v: i for i, v in enumerate(xs)}
    yi = {v: i for i, v in enumerate(ys)}
    grid = [[False] * max(len(ys) - 1, 0) for _ in range(max(len(xs) - 1, 0))]
    for x1, y1, x2, y2 in rects:
        for i in range(xi[x1], xi[x2]):
            for j in range(yi[y1], yi[y2]):
                grid[i][j] = True
    return xs, ys, grid


def union_area(rects):
    xs, ys, grid = _prepare(rects)
    total = 0
    for i, col in enumerate(grid):
        for j, on in enumerate(col):
            if on:
                total += (xs[i + 1] - xs[i]) * (ys[j + 1] - ys[j])
    return total


def union_perimeter(rects):
    xs, ys, grid = _prepare(rects)
    nx = len(grid)
    total = 0
    for i in range(nx):
        for j in range(len(grid[i])):
            if not grid[i][j]:
                continue
            w = xs[i + 1] - xs[i]
            h = ys[j + 1] - ys[j]
            if i == 0 or not grid[i - 1][j]:
                total += h
            if i == nx - 1 or not grid[i + 1][j]:
                total += h
            if j == 0 or not grid[i][j - 1]:
                total += w
            if j == len(grid[i]) - 1 or not grid[i][j + 1]:
                total += w
    return total
