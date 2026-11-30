"""Human readable durations."""


def format_duration(seconds):
    """Format a whole number of `seconds` as e.g. "1h 5m 7s".

    Only non-zero parts are shown, in the order hours, minutes, seconds:

    >>> format_duration(3661)
    '1h 1m 1s'
    >>> format_duration(90)
    '1m 30s'
    >>> format_duration(3600)
    '1h'

    Hours are not rolled over into days (100000 seconds is "27h 46m 40s").
    Zero seconds is "0s". Raises ValueError for negative input.
    """
    if seconds < 0:
        raise ValueError("seconds must not be negative")
    hours, rest = divmod(seconds, 3600)
    minutes = rest // 60
    secs = rest % 60
    parts = []
    if hours:
        parts.append("%dh" % hours)
    if minutes:
        parts.append("%dm" % minutes)
    if secs:
        parts.append("%ds" % secs)
    return " ".join(parts) or "0s"
