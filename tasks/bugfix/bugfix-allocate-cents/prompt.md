The payments team uses `allocate` / `split_evenly` from `allocate.py` to split bills and refunds. They report:

- `allocate(100, [1, 1, 1])` gives `[33, 33, 34]`; the extra cent should go to the first participant (`[34, 33, 33]`). Similar problems appear whenever several entries tie.
- Refunds (negative totals) are split differently from the original charge: `allocate(-100, [1, 1, 1])` does not mirror `allocate(100, [1, 1, 1])`.
- A participant with weight 0 (e.g. an observer who pays nothing) makes the whole call fail with `ValueError`.

Fix the module so that it matches its docstrings.
