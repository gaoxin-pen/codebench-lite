Implement two functions in `perimeter.py`. Each takes a list of axis-aligned rectangles `(x1, y1, x2, y2)` with integer coordinates and `x1 < x2`, `y1 < y2`; a rectangle covers the half-open region `x1 <= x < x2`, `y1 <= y < y2`. Rectangles may overlap, touch, be nested or be identical. Raise `ValueError` if any rectangle is not of this form.

- `union_area(rects)`: area of the union of all rectangles.
- `union_perimeter(rects)`: total length of the boundary of the union. Where two rectangles share an edge (or overlap), that stretch is interior and is not counted. The boundaries of holes (empty regions completely enclosed by the union) are counted too. Rectangles that meet only at a single corner point add their perimeters as usual.

An empty list gives `0` for both. Coordinates can be large (up to about 10**9), so do not iterate over unit cells.

Examples: `[(0,0,2,2), (2,0,4,2)]` has area 8 and perimeter 12; the L-shape `[(0,0,4,2), (0,0,2,4)]` has area 12 and perimeter 16; four rectangles forming a square ring around a unit hole, `[(0,0,3,1),(0,2,3,3),(0,1,1,2),(2,1,3,2)]`, have area 8 and perimeter 16 (12 outside plus 4 around the hole).
