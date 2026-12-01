Implement `allocate(total, items)` in `quota.py`. It splits the non-negative integer `total` among consumers, which may be organised in groups. `items` is a list of nodes. A **leaf** is a tuple `(weight, lo, hi)` of integers: the consumer's share weight, its minimum and its maximum. A **group** is a tuple `(weight, lo, hi, children)` where `children` is a list of nodes (leaves or groups, possibly empty); a node is a group exactly when its tuple has 4 elements. The result mirrors the input: a list with one entry per item, in the same order, where a leaf gives an `int` and a group gives the (nested) list of its children's results. For flat input (leaves only) this is a plain list of ints summing to `total`.

## Effective bounds of groups

For a leaf, the effective bounds are `lo` and `hi`. For a group, `lo_eff = max(lo, sum of children lo_eff)` and `hi_eff = min(hi, sum of children hi_eff)` (an empty group has `hi_eff = 0` and result `[]`). A group's amount is the integer its parent assigns to it (below) and is split among its children by the same procedure; the group's own `weight` is only used when its parent splits.

## Definition (for one list of nodes and an integer amount `total`)

The two steps below are applied to the top-level `items` with `total`, and then recursively to the children of each group with the integer that group received. `lo_i`, `hi_i` are the effective bounds of the nodes of the list being split.

1. **Ideal (real-valued) split.** There is a unique non-negative rational number `L` such that, with `x_i = min(hi_i, max(lo_i, weight_i * L))`, the sum of all `x_i` equals `total`. (Each consumer gets a share proportional to its weight, but never less than `lo` nor more than `hi`; the same `L` is used for everybody.) The `x_i` themselves are uniquely determined even if several values of `L` work. All arithmetic must be exact: use integers or `fractions.Fraction`, never floats (tests use values above 2**60 where floats are wrong).
2. **Rounding to integers (largest remainder).** Let `f_i = floor(x_i)` and `r_i = x_i - f_i`. Let `k = total - sum(f_i)` (this is always a whole number between 0 and the number of items with `r_i > 0`). Give `+1` to the `k` items with the largest `r_i`; among equal `r_i`, the lower index wins. Only items with `r_i > 0` can receive a unit. The result is `f_i` plus the optional `+1`.

Because `x_i` lies in `[lo_i, hi_i]` and the bounds are integers, the rounded values also respect the bounds.

## Validation (raise `ValueError`)

- `total < 0`;
- any `weight <= 0` or `lo < 0` or `lo > hi` on any node at any depth (checked on the given `lo`/`hi`);
- a group with `lo_eff > hi_eff`;
- at the top level `sum(lo_eff) > total` or `sum(hi_eff) < total` (so an empty `items` list is valid only for `total == 0`, and returns `[]`).

## Examples

- `allocate(10, [(1, 0, 100)] * 3)` -> `[4, 3, 3]` (ideal 10/3 each, equal remainders, lowest index first).
- `allocate(10, [(1, 0, 2), (1, 0, 100), (1, 0, 100)])` -> `[2, 4, 4]` (the first is capped at 2, the other two split the remaining 8 evenly).
- `allocate(10, [(1, 4, 100), (1, 0, 100)])` -> `[5, 5]`; `allocate(10, [(1, 8, 100), (1, 0, 100)])` -> `[8, 2]` (the first one's minimum 8 exceeds its proportional share).
- `allocate(7, [(2, 0, 100), (1, 0, 100)])` -> ideal `14/3` and `7/3`; floors 4 and 2, `k = 1`, remainders 2/3 and 1/3, so `[5, 2]`.

- `allocate(10, [(1, 0, 100, [(1, 0, 3), (1, 0, 100)]), (1, 0, 100, [])])` -> the empty group has `hi_eff = 0`; so everything goes to the first group, which gets 10 and splits it as 3 and 7: `[[3, 7], []]`.
- `allocate(9, [(1, 5, 100, [(1, 0, 100), (1, 0, 100)]), (4, 0, 100)])` -> the group has `lo_eff = 5`; with `L = 1` the group would get 1 (below its minimum) so it gets 5 and the leaf gets `4 * 1 = 4`: `[[3, 2], 4]` (the group's 5 is split 2.5/2.5 with the tie going to index 0).

`items` (counting all nodes) may hold up to 20 000 entries and the tests use inputs where the caps are staggered so that each cap becomes active at a different point; an approach that repeatedly re-scans all items every time one more consumer saturates is too slow. The input list must not be modified.
