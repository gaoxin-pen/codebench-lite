`units.evaluate(text)` evaluates expressions such as `5 km + 300 m` and returns a `Quantity` (exact `Fraction` value plus unit name). Extend it. Everything that works today must keep working.

New syntax and semantics:

1. **Plain numbers.** A number without a unit is a dimensionless quantity: `Quantity(value, None)`, `unit is None`.
2. **`*` and `/`** bind tighter than `+` and `-`, all four are left-associative. Rules for the operands:
   - number * number, number / number: dimensionless result.
   - quantity * number, number * quantity, quantity / number: a quantity in the unit of the quantity operand.
   - quantity / quantity of the same dimension (for example `3 km / 500 m`): a dimensionless number equal to the ratio of the two amounts (`6` in that example).
   - quantity * quantity, number / quantity, and quantity / quantity of different dimensions raise `DimensionError`.
   - division by zero raises `ZeroDivisionError`.
3. **Parentheses** group sub-expressions.
4. **`+` / `-`** keep their meaning: the result is in the unit of the left operand (the right operand is converted). Adding a dimensionless number to a dimensionless number is fine and gives a dimensionless number; mixing a number with a quantity, or different dimensions, raises `DimensionError`.
5. **Conversion suffix.** An expression may end with `in <unit>` (for example `5 km + 300 m in m`), which converts the final result to that unit (value stays an exact `Fraction`). The word `in` is a keyword and cannot be used as a unit. A dimensionless result or a unit of another dimension raises `DimensionError`; an unknown unit raises `UnknownUnitError`.

Numbers are unsigned, possibly with a decimal part (`1.5`), and are parsed exactly (`Fraction("1.5")`). A unit may only directly follow a number (`5 km`, not `(2+3) km`). Units are those in `units/registry.py`. Any malformed input (stray characters, missing operand, unbalanced parenthesis, trailing tokens) raises `ParseError`. `DimensionError`, `UnknownUnitError` and `ParseError` (all in `units/errors.py`, importable from `units`) derive from `UnitsError`.
