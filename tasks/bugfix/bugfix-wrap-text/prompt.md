`wrap` in `wrap.py` is used to format release notes and has two visible problems:

- Lines come out shorter than they need to be. `wrap("aaa bbb ccc", 7)` returns `["aaa", "bbb", "ccc"]`; lines that are exactly `width` characters long are never produced, so it should return `["aaa bbb", "ccc"]`.
- `wrap("", 10)` returns `[""]` (and so does whitespace-only text), which makes the renderer print a stray blank paragraph. It should return no lines at all.

Fix `wrap` so it matches its docstring.
