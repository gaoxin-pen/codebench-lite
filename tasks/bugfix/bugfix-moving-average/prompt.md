Users report two problems with `moving_average` in `stats.py`:

- The result is always one element short; the average of the last window is missing.
- `moving_average(values, 0)` crashes with `ZeroDivisionError` instead of raising `ValueError`.

Fix the function so it matches its docstring. Keep the signature unchanged.
