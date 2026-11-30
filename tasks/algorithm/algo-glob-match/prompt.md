Implement `glob_match(pattern, path)` in `globmatch.py`. It returns `True` if the whole `path` matches the glob `pattern`, else `False`. Matching is case-sensitive.

Both strings are split on `/` into segments (so `""` is one empty segment, `"a//b"` has an empty middle segment, and a leading or trailing `/` produces empty edge segments). The `/` split is done first, before any other parsing of the pattern.

A pattern segment that is exactly `**` matches zero or more whole path segments (`a/**/b` matches `a/b` and `a/x/y/b`; `a/**` matches `a`; `**/x` matches `x`). Every other pattern segment matches exactly one path segment, using these rules inside the segment (a `**` that is part of a longer segment, such as `a**b`, or `***`, behaves like a single `*`):

- `*` matches any run of characters, including none.
- `?` matches exactly one character.
- `[set]` matches one character from the set; `[!set]` matches one character not in the set. A set holds literal characters and ranges `lo-hi` (inclusive, by code point). A `]` placed first in the set (right after `[` or `[!`) is a literal `]`. A `-` that is first or last in the set is literal. A range with `lo > hi` is an error.
- `\` makes the next character literal, both outside and inside a set (`\*`, `\?`, `\[`, `\\`, `[a\-z]`, `[\]]`). A `\` that is the last character of a segment is an error. The segment `\*\*` is therefore not a `**` segment but the literal text `**`.
- A `]` outside a set is an ordinary character.
- Every other character matches itself.

Raise `ValueError` for an unterminated `[` set, a bad range, or a trailing `\`. The whole pattern is validated first: the error is raised even if the path could never match (for instance because of segment counts).
