def ip_to_int(text):
    """Dotted IPv4 text -> int, or ValueError."""
    raise NotImplementedError


def cidr_range(cidr):
    """Return (first, last) integer addresses of the CIDR block, or ValueError."""
    raise NotImplementedError


def cidr_contains(cidr, ip):
    """True if dotted address `ip` is inside the CIDR block."""
    raise NotImplementedError
