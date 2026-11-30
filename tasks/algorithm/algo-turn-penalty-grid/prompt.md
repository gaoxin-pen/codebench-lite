Implement `min_cost(grid, turn_cost)` in `route.py`. `grid` is a non-empty list of equal-length strings using only these characters: `S` (start, exactly one), `E` (end, exactly one), `.` (open) and `#` (wall).

You travel between orthogonally adjacent cells (up, down, left, right) through non-wall cells (`S` and `E` count as open). The cost of a route is:

- 1 for every step, plus
- `turn_cost` for each 90-degree change of direction between two consecutive steps, or `2 * turn_cost` for a 180-degree reversal (stepping back onto the cell you just left).
- The first step has no turn cost (you may start facing any direction).

Return the minimum total cost to get from `S` to `E`, or `-1` if `E` cannot be reached. Cells may be revisited. Example: for `["S..", "..E"]` every shortest route has 3 steps and at least one turn, so the cost is `3 + turn_cost`. For `["SE"]` the cost is `1`.

Raise `ValueError` if `turn_cost` is negative (an int is expected), the grid is empty, rows differ in length, a character is not one of `S E . #`, or there is not exactly one `S` and one `E`.
