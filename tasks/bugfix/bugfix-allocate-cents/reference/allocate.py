"""Split an amount of money (integer cents) proportionally."""


def allocate(total, weights):
    """Split `total` cents between the `weights`, proportionally.

    Returns a list of ints, in the same order as `weights`, that adds up to
    exactly `total`.

    * Each share starts as the exact proportional amount rounded down.
    * The cents left over are handed out one at a time to the entries with
      the largest fractional remainders; entries with equal remainders are
      served in input order (lower index first).
    * Weights are non-negative integers; a weight of 0 gets a share of 0.
    * A negative `total` is allocated like its absolute value and then
      negated, so allocate(-100, w) == [-x for x in allocate(100, w)].
    * Raises ValueError for an empty list, a negative weight, or when all
      weights are zero. `weights` is not modified.

    Example: allocate(100, [1, 1, 1]) == [34, 33, 33]
    """
    if not weights:
        raise ValueError("weights must not be empty")
    if any(w < 0 for w in weights):
        raise ValueError("weights must not be negative")
    whole = sum(weights)
    if whole == 0:
        raise ValueError("weights must not all be zero")
    if total < 0:
        return [-x for x in allocate(-total, weights)]
    shares = [total * w // whole for w in weights]
    remainders = [total * w % whole for w in weights]
    leftover = total - sum(shares)
    order = sorted(range(len(weights)), key=lambda i: (-remainders[i], i))
    for i in order[:leftover]:
        shares[i] += 1
    return shares


def split_evenly(total, parts):
    """Split `total` cents into `parts` shares that differ by at most one cent,
    earlier shares getting the extra cents."""
    if parts < 1:
        raise ValueError("parts must be at least 1")
    return allocate(total, [1] * parts)
