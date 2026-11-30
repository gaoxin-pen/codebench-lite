Implement three functions in `rects.py`. A rectangle is a tuple `(x1, y1, x2, y2)` of integers with `x1 < x2` and `y1 < y2`; it covers the half-open region `x1 <= x < x2`, `y1 <= y < y2`.

- `overlap_area(a, b)`: the area of the intersection of two rectangles. Rectangles that only touch along an edge or corner, or are disjoint, give `0`.
- `bounding_box(rects)`: the smallest rectangle that contains every rectangle in the (non-empty) list. Raise `ValueError` if the list is empty.
- `contains(outer, inner)`: `True` if `inner` lies entirely inside `outer`; sharing edges is allowed, and a rectangle contains itself.

Example: `overlap_area((0,0,4,4), (2,2,6,6))` is `4`; `bounding_box([(0,0,1,1),(5,-2,6,3)])` is `(0,-2,6,3)`.
