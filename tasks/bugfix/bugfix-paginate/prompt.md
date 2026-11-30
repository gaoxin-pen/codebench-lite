The `paginate` helper in `paginate.py` returns wrong data:

- `paginate(list(range(10)), 1, 3)` returns items `[3, 4, 5]` for page 1; the first page should be `[0, 1, 2]`.
- Requesting the last page of a list that does not divide evenly fails: with 10 items and `per_page=3` there should be 4 pages, but requesting page 4 raises `ValueError`.
- `paginate([], 1, 5)` raises `ValueError`; an empty list should give one empty page.

Fix `paginate` so it behaves as documented.
