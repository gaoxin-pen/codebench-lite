import random
import unittest

from route import min_cost


def brute(grid, t):
    """Bellman-Ford style relaxation over (cell, heading) states."""
    h, w = len(grid), len(grid[0])
    heads = [(-1, 0), (0, 1), (1, 0), (0, -1)]
    INF = float("inf")
    dist = {}
    for r in range(h):
        for c in range(w):
            for k in range(4):
                dist[(r, c, k)] = INF
    for r in range(h):
        for c in range(w):
            if grid[r][c] == "S":
                for k in range(4):
                    dist[(r, c, k)] = 0
    changed = True
    while changed:
        changed = False
        for (r, c, k), d in list(dist.items()):
            if d == INF:
                continue
            for nk, (dr, dc) in enumerate(heads):
                nr, nc = r + dr, c + dc
                if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != "#":
                    diff = abs(nk - k)
                    diff = min(diff, 4 - diff)
                    nd = d + 1 + diff * t
                    if nd < dist[(nr, nc, nk)]:
                        dist[(nr, nc, nk)] = nd
                        changed = True
    best = min(dist[(r, c, k)] for r in range(h) for c in range(w) for k in range(4) if grid[r][c] == "E")
    return -1 if best == INF else best


class MinCostTest(unittest.TestCase):
    def test_adjacent_and_straight(self):
        self.assertEqual(min_cost(["SE"], 100), 1)
        self.assertEqual(min_cost(["S.E"], 100), 2)
        self.assertEqual(min_cost(["E.S"], 100), 2)
        self.assertEqual(min_cost(["S", ".", "E"], 7), 2)

    def test_single_turn(self):
        self.assertEqual(min_cost(["S..", "..E"], 5), 8)
        self.assertEqual(min_cost(["S..", "..E"], 0), 3)

    def test_open_field(self):
        self.assertEqual(min_cost(["S..", "...", "..E"], 10), 14)
        self.assertEqual(min_cost(["S..", "...", "..E"], 0), 4)

    def test_forced_detour(self):
        grid = ["S....", "####.", "E...."]
        self.assertEqual(min_cost(grid, 0), 10)
        self.assertEqual(min_cost(grid, 3), 16)

    def test_fewer_turns_beats_fewer_steps(self):
        grid = [
            "S.......",
            "..#####.",
            "..#...E.",
            "..#.....",
            "........",
        ]
        for t in (0, 1, 2, 5, 20):
            with self.subTest(t=t):
                self.assertEqual(min_cost(grid, t), brute(grid, t))

    def test_turn_cost_changes_route_choice(self):
        grid = [
            "S...",
            "....",
            "...E",
        ]
        self.assertEqual(min_cost(grid, 1), 6)
        self.assertEqual(min_cost(grid, 1000), 5 + 1000)

    def test_unreachable(self):
        self.assertEqual(min_cost(["S#E"], 1), -1)
        self.assertEqual(min_cost(["S#.", "##.", "..E"], 1), -1)

    def test_random_against_brute_force(self):
        rng = random.Random(424242)
        for trial in range(60):
            h, w = rng.randint(1, 5), rng.randint(2, 6)
            cells = [[("#" if rng.random() < 0.25 else ".") for _ in range(w)] for _ in range(h)]
            spots = [(r, c) for r in range(h) for c in range(w)]
            rng.shuffle(spots)
            (sr, sc), (er, ec) = spots[0], spots[1]
            cells[sr][sc] = "S"
            cells[er][ec] = "E"
            grid = ["".join(row) for row in cells]
            t = rng.choice([0, 1, 2, 3, 7])
            with self.subTest(trial=trial, grid=grid, t=t):
                self.assertEqual(min_cost(grid, t), brute(grid, t))

    def test_invalid(self):
        bad = [
            ([], 1), (["S.."], 1), (["E.."], 1), (["SSE"], 1), (["SEE"], 1), (["S.", "E"], 1),
            (["S.x", "..E"], 1), (["S.E"], -1), ([""], 1),
        ]
        for grid, t in bad:
            with self.subTest(grid=grid, t=t):
                with self.assertRaises(ValueError):
                    min_cost(grid, t)


if __name__ == "__main__":
    unittest.main()
