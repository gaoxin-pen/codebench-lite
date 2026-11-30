Implement `apply_edits(text, edits)` in `edits.py`. `edits` is a list of `(start, end, replacement)` tuples. Each one means "replace `text[start:end]` with `replacement`", where `start` and `end` are indices into the **original** `text`. All edits are applied simultaneously: later edits do not see the effect of earlier ones, and the result is returned as a new string.

Validity (raise `ValueError` otherwise):

- `0 <= start <= end <= len(text)` for every edit.
- No two edits conflict. A range edit (`start < end`) conflicts with another range edit if the two ranges share at least one character, and with a pure insertion (`start == end`) if the insertion point lies strictly inside the range (`start < point < end`). Ranges that merely touch (one ends where the other starts) are fine, and an insertion at either boundary of a range is fine. Two range edits with identical bounds conflict. Multiple insertions at the same point do not conflict.

Order of output pieces: edits are applied in order of `(start, end)`, and edits with identical `(start, end)` (only possible for insertions) keep their order in `edits`. Consequently an insertion at point `p` comes before a range edit that starts at `p`, and after a range edit that ends at `p`.

Examples on `"abcdef"`: `[(2, 4, "X"), (2, 2, "I")]` -> `"abIXef"`; `[(2, 4, "X"), (4, 4, "I")]` -> `"abXIef"`; `[(3, 3, "A"), (3, 3, "B")]` -> `"abcABdef"`; `[(0, 2, "X"), (2, 4, "Y")]` -> `"XYef"`.

An empty list returns `text` unchanged. The `edits` argument must not be modified.
