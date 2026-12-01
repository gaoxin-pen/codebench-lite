Bug reports for the `logstats` library (log analysis). The intended rules are in the docstrings of the modules.

1. `list(batched(range(5), 2))` returns `[[4], [4], [4]]`; expected `[[0, 1], [2, 3], [4]]`.
2. `window_start(70, 60, origin=15)` returns 75, after the timestamp; the window containing 70 is `[15, 75)`. Timestamps before the origin are affected too (`window_start(14, 60, origin=15)` should be -45), and so is `count_by_window`.
3. `percentile([1, 2, 3, 4], 50)` returns 3; expected 2. Over the values 1..10, p=90 must give 9, p=70 must give 7 and p=100 must give 10.
4. `top_services` lists equally busy services in order of first appearance in the input.
5. Paging through events with `paginate`: when several events share one timestamp and a page boundary falls inside that group, the remaining events of the group never show up. And when the number of events is an exact multiple of the page size, one more (empty) page is returned after the last full one.
6. `summarize(parse_lines(lines))` (a generator, not a list) reports a correct `total`... but empty `top_services`, `windows` and `median_gap`. With a list of the same events everything is right.
7. `CachedReporter.summary(min_level="ERROR")` called after `summary()` with otherwise identical arguments returns the unfiltered numbers.
8. `summarize(events, until=30)` counts events at exactly ts=30.
9. `sliding_counts([ev(0), ev(60)], 60, 60)` returns `[(0, 2)]`: the event at ts=60 is counted in the window `[0, 60)` and the window containing the last event is missing. Expected `[(0, 1), (60, 1)]`.
10. Log lines like `1 warn api slow` or `2 Warning api slow` or `3 err db down` are reported as malformed and skipped by `parse_lines` (the docstring says levels are case-insensitive with aliases).
11. `histogram([-1, 5], 10)` returns `{0: 2}`; expected `{-10: 1, 0: 1}`.
12. `error_rate_bps` rounds down: 2 errors in 3 events gives 6666, expected 6667 (half up; 1 error in 16000 events is 0.625 bps, so 1).

Fix the library. Everything that already works (parsing, window zero-filling, cursor semantics for distinct timestamps, cache invalidation on `add`, copies returned by the cache) must keep working.
