Implement two functions in `money.py`. All amounts are integers in cents.

`format_cents(cents)` returns a display string: a dollar sign, the whole dollars with `,` thousands separators, a dot, and exactly two digits of cents. Negative amounts put the minus sign before the dollar sign.

- `format_cents(123456)` -> `"$1,234.56"`
- `format_cents(5)` -> `"$0.05"`
- `format_cents(-507)` -> `"-$5.07"`
- `format_cents(0)` -> `"$0.00"`

`split_evenly(total_cents, parts)` splits a non-negative amount into `parts` integer shares that sum exactly to `total_cents`. Shares differ by at most one cent; the extra cents (`total_cents % parts` of them) go to the first shares, one each. Example: `split_evenly(100, 3)` -> `[34, 33, 33]`.

Raise `ValueError` if `parts < 1` or `total_cents < 0`.
