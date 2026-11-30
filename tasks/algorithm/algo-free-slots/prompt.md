Implement `common_free(busy, day_start, day_end, min_len)` in `slots.py`. Times are integer minutes.

`busy` is a list with one entry per person; each entry is a list of `(start, end)` busy intervals, half-open (`start <= t < end`). Intervals within a person (and across people) may be unsorted, overlapping, duplicated, or extend outside the day. The function returns a list of `(start, end)` tuples, sorted by start: the maximal windows inside `[day_start, day_end)` during which nobody is busy and whose length `end - start` is at least `min_len`.

Details:

- Busy intervals that touch (`end` of one equals `start` of another) leave no gap between them.
- Busy intervals are clipped to the day. A zero-length interval (`start == end`) has no effect.
- If `day_start >= day_end` the result is `[]`. If `busy` is empty (or all entries empty) the whole day is one window, if it is long enough.
- Raise `ValueError` if `min_len < 1` or any interval has `start > end`. These checks apply to every interval given (even ones outside the day) and take precedence over the empty-day rule, so `common_free([[(5, 1)]], 100, 100, 1)` raises.

Example: `common_free([[(540, 600)], [(570, 650)]], 540, 780, 30)` -> `[(650, 780)]`.
