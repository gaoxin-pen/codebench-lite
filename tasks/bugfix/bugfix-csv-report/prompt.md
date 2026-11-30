The monthly spending report (`report.py`, using `csvlite.py`) is wrong on real exports:

- A category such as `"Office, supplies"` is fine, but a note column containing `"say ""hi"""` loses its quotes (`say hi` instead of `say "hi"`).
- Rows that end with an empty last column (`food,3.5,`) are rejected with "expected 3 fields".
- Some amounts are one cent short: `"0.29"` becomes 28 cents, `"4.35"` becomes 434 cents.
- Categories with the same total appear in whatever order they were first seen; they should be sorted by name.
- Amounts like `"1.234"` are silently accepted although only two decimals are allowed.

Fix the code in both files so it behaves as documented.
