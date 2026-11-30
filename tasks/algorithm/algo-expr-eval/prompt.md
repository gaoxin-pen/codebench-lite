Implement `evaluate(expr)` in `calc.py`. It evaluates an integer arithmetic expression string and returns an `int`.

Tokens: unsigned decimal integer literals (digits only; leading zeros are fine, `"007"` is 7), the operators `+ - * / % ^`, and parentheses. Spaces and tabs between tokens are ignored. Any other character is invalid.

Precedence, highest first:

1. `^` exponentiation, right-associative: `2^3^2 == 2^(3^2) == 512`. Its operands are an atom (number or parenthesised expression) on the left and a *unary* expression on the right, so `2^-1` and `2^+3` parse.
2. Unary `+` and `-` (may repeat: `--3 == 3`). Unary minus is below `^`: `-2^2 == -4`, `-(3)^2 == -9`.
3. `*`, `/`, `%`, left-associative.
4. Binary `+`, `-`, left-associative.

Semantics:

- `/` is integer division truncating toward zero (`-7/2 == -3`, `7/-2 == -3`). `%` is the matching remainder, `a == (a/b)*b + a%b`, so it takes the sign of the left operand (`-7%3 == -1`, `7%-3 == 1`).
- Division or remainder by zero raises `ZeroDivisionError`.
- An exponent that is negative raises `ValueError`. `0^0 == 1`.
- The whole string is parsed before anything is evaluated: any syntax problem (empty input, unbalanced parentheses, missing operand, two numbers in a row, `()`, `2**3`, invalid characters, a decimal point, ...) raises `ValueError`, even if an earlier part would have divided by zero.
