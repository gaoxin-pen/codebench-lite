`format_duration` in `duration.py` shows wrong values on the job-runtime page:

- `format_duration(3661)` shows `1h 61m 1s` instead of `1h 1m 1s`. Anything over an hour has inflated minutes.
- `format_duration(0)` renders an empty string; it should say `0s`.

Fix it to match the docstring.
