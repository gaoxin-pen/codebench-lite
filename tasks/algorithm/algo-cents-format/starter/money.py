def format_cents(cents):
    """Return e.g. "$1,234.56"; negative values look like "-$5.07"."""
    raise NotImplementedError


def split_evenly(total_cents, parts):
    """Return a list of `parts` ints summing to total_cents, larger shares first.

    Raise ValueError if parts < 1 or total_cents < 0.
    """
    raise NotImplementedError
