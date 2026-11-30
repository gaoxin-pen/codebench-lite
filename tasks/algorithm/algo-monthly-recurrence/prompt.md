Implement `monthly_nth_weekday(start, count, weekday, nth, interval=1, exclude=())` in `recur.py`. It generates the first `count` dates of a calendar recurrence rule such as "the second Friday of every month".

- `start` is a `datetime.date`. Candidate months are the month containing `start`, then every `interval` months after it (`interval=1` is every month, `interval=3` is quarterly, `12` is yearly in `start`'s month). This month sequence is anchored on `start`'s month even if that month produces no result.
- In each candidate month the candidate date is the `nth` occurrence of `weekday` (0 = Monday ... 6 = Sunday, like `date.weekday()`). `nth` is `1`..`5`, or `-1` for the last occurrence. If the month has no such occurrence (for example no fifth Friday), that month yields nothing and is skipped; it does not count toward `count`.
- Candidates before `start` are dropped (a candidate equal to `start` is kept). Candidates found in `exclude` (an iterable of `date` objects) are dropped and do not count toward `count`; nothing replaces them.
- Return a list of `count` `datetime.date` objects in increasing order. `count == 0` returns `[]`.
- Raise `ValueError` if `count < 0`, `weekday` is not in `0..6`, `nth` is not one of `1,2,3,4,5,-1`, or `interval < 1`.

Example: the second Friday (`weekday=4, nth=2`) from `date(2024, 1, 1)`, `count=3` gives `2024-01-12`, `2024-02-09`, `2024-03-08`. Starting at `date(2024, 1, 13)` instead skips January and begins with `2024-02-09`.
