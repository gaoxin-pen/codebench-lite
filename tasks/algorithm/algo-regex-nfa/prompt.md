Implement `full_match(pattern, text)` in `regexlite.py`. It returns `True` if the **entire** `text` is matched by `pattern`, otherwise `False`. It raises `ValueError` if `pattern` is malformed. Do not use the `re` module (its matcher backtracks and is exponentially slow on some patterns); the tests use patterns and texts on which a backtracking matcher takes far longer than the time limit. Texts are up to 20 000 characters and patterns up to 300 characters.

## Pattern syntax

```
pattern := alt
alt     := concat ('|' concat)*
concat  := piece*                (may be empty)
piece   := atom quant*           (zero or more quantifiers may follow an atom, applied left to right)
atom    := literal | '.' | '(' alt ')'
quant   := '*' | '+' | '?' | '{' m '}' | '{' m ',' '}' | '{' m ',' n '}'
```

- `literal` is any character other than the special characters `\ . | * + ? ( ) { }`, or a backslash followed by any single character (which then stands for that character literally, e.g. `\.`, `\\`, `\a` is just `a`).
- `.` matches exactly one arbitrary character (including a newline).
- Groups `( ... )` only group (there are no captures). An empty alternative is allowed anywhere an `alt`/`concat` may be empty: `""`, `"a|"`, `"()"`, `"(|a)b"` are all valid, and an empty concat matches only the empty string.
- `x*` is zero or more, `x+` one or more, `x?` zero or one, `x{m}` exactly m, `x{m,}` at least m, `x{m,n}` between m and n inclusive, where `m` and `n` are decimal integers written with digits only (leading zeros allowed). Quantifiers stack: `a**`, `a+?`, `(ab{2}){3}` and `a{2}{3}` (= `a{6}`) are valid. Because matching is a yes/no question on the whole text, there are no greedy/lazy distinctions.
- Quantified groups that can match the empty string are fine, e.g. `(a*)*b`, `(a?|b?)+` and `(){5}`.
- `|` has the lowest precedence, then concatenation, then quantifiers.

## Malformed patterns (raise `ValueError`)

- A quantifier with nothing to apply to: at the start of the pattern, right after `(`, or right after `|` (for example `*a`, `(+a)`, `a|*`, `{2}`).
- An unmatched `(` or `)`.
- A `{` that does not start a well-formed quantifier (`a{`, `a{x}`, `a{,3}`, `a{2`, `a{2,x}`, `a{ 2}`), or a `}` that is not part of a quantifier (`a}`) unless escaped.
- `{m,n}` with `m > n`, or any count (`m` or `n`) greater than 100.
- A backslash as the last character of the pattern.

A malformed pattern raises `ValueError` even if the text could never reach the malformed part, and even for an empty `text`. In tests the total expanded size of counted repetitions stays below 50 000 pattern positions.
