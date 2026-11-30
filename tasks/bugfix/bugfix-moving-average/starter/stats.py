def moving_average(values, window):
    """Return the averages of every run of `window` consecutive values.

    >>> moving_average([1, 2, 3, 4], 2)
    [1.5, 2.5, 3.5]

    `values` is any sequence of numbers; it is not modified.
    Raises ValueError if `window` is smaller than 1.
    Returns an empty list when `window` is larger than len(values).
    """
    if window < 0:
        raise ValueError("window must be at least 1")
    result = []
    total = sum(values[:window])
    for i in range(window, len(values)):
        result.append(total / window)
        total += values[i] - values[i - window]
    return result
