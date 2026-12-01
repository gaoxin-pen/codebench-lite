`minisql` is a small in-memory SQL `SELECT` engine (tokenizer -> parser -> planner -> executor). Today it has no notion of NULL and only supports inner joins. Add NULL support and `LEFT JOIN`. Everything that works today must keep working. Read the docstrings in `planner.py` first: they describe the logical semantics the executor must preserve.

### Syntax
- `NULL` is a literal usable anywhere an expression is allowed.
- `expr IS NULL` and `expr IS NOT NULL` are comparison-level expressions (same precedence level as `=`, `<` ...). They are never NULL themselves: they return `True`/`False`. Example: `WHERE a + 1 IS NULL`, `WHERE NOT b IS NULL`.
- `LEFT JOIN` and `LEFT OUTER JOIN` (same thing) can be mixed freely with `JOIN` / `INNER JOIN`, any number of joins, with aliases as today. `LEFT`, `OUTER`, `IS` and `NULL` become keywords (case-insensitive, like the others).

### Values and three-valued logic
- A table cell that is `None` (the `Database.insert` API already accepts it) is NULL; a NULL cell comes back as `None` in `Result.rows`.
- Arithmetic (`+ - * /`, unary `-`) and comparisons (`= != < <= > >=`) with a NULL operand evaluate to NULL, including `NULL = NULL` and `NULL != NULL`. A NULL operand is never a type error.
- `NOT NULL` is NULL. `AND`: false if either side is false, otherwise NULL if either side is NULL, otherwise true. `OR`: true if either side is true, otherwise NULL if either side is NULL, otherwise false.
- `WHERE` and `ON` keep a row only when the predicate evaluates to true (NULL drops the row).

### LEFT JOIN
- For each row built so far, every right-table row for which `ON` is true produces a combined row. If none does, one combined row is produced with all columns of the right table set to NULL.
- `ON` decides matching only; it never removes left rows. `WHERE` is applied after all joins, so e.g. `WHERE o.id IS NULL` finds left rows without a match, and `WHERE o.total > 5` removes the null-extended rows. The query result must be exactly what the logical semantics in `planner.py` describe, whatever optimisation the planner applies.
- Row order: left rows keep their order; for one left row, matches come in right-table order.

### Aggregates, grouping, sorting, output
- `COUNT(*)` counts rows. `COUNT(expr)`, `SUM`, `MIN`, `MAX`, `AVG` ignore rows where the argument is NULL. `COUNT(expr)` is 0 and the other four are NULL when there is no non-NULL input (this also applies to an aggregate query without GROUP BY over zero rows, which still yields one row). `AVG` returns `sum / count` as a float.
- `GROUP BY`: all NULL values of a key form a single group (groups are still output in order of first appearance, as today).
- `ORDER BY`: NULL sorts before every non-NULL value in ascending order and after every non-NULL value in descending order. Sorting stays stable and multi-key as today.
- `format_table` prints NULL as `NULL`.
- Errors: all failures remain `SqlError` subclasses (`ParseError` for malformed text such as `IS 5`, `LEFT` without `JOIN`; `ExecError` for the semantic errors that exist today).

### More expressions and clauses
- `expr [NOT] IN (e1, e2, ...)` is a comparison-level expression (like `IS NULL`). It needs at least one item, each item an additive-level expression (e.g. `a + 1`, `NULL`); an empty list is a `ParseError`. Semantics: if `expr` is NULL the result is NULL. Otherwise the items are evaluated and compared with `expr` using the semantics of `=` (including its errors for incomparable types, which only occur when that item is reached), left to right, stopping at the first match: a match gives true; no match gives NULL if any item was NULL, else false. `NOT IN` is the negation: true/false flip, NULL stays NULL (so `2 NOT IN (1, NULL)` is NULL).
- `COALESCE(e1, e2, ...)` (case-insensitive name, at least one argument, otherwise `ParseError`) returns the first argument that is not NULL, evaluating arguments lazily left to right (`COALESCE(1, 1 / 0)` is `1`), or NULL if all are NULL. Its default output column name is `coalesce`.
- `HAVING expr` goes after `GROUP BY` and before `ORDER BY`. It keeps the groups for which `expr` is true. `expr` may use aggregates and the same non-aggregate columns that SELECT and ORDER BY may use (a bare column that is not in GROUP BY is an `ExecError`, exactly as in SELECT). `HAVING` without `GROUP BY` makes the query aggregated with one group. Aggregates in WHERE or ON remain an `ExecError`.
- `HAVING` and `IN` become keywords.
- All of the above must work together with `LEFT JOIN`, NULL semantics and the planner's WHERE handling (for example `WHERE COALESCE(o.id, 0) = 0` or `WHERE o.id IN (1, 2)` on the right side of a LEFT JOIN).
