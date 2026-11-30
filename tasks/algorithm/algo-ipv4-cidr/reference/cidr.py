def _num(part, maxlen):
    if not (1 <= len(part) <= maxlen) or not part.isascii() or not part.isdigit():
        raise ValueError("bad number")
    if len(part) > 1 and part[0] == "0":
        raise ValueError("leading zero")
    return int(part)


def ip_to_int(text):
    if not isinstance(text, str):
        raise ValueError("not text")
    parts = text.split(".")
    if len(parts) != 4:
        raise ValueError("need four parts")
    value = 0
    for p in parts:
        n = _num(p, 3)
        if n > 255:
            raise ValueError("octet out of range")
        value = value * 256 + n
    return value


def cidr_range(cidr):
    if not isinstance(cidr, str) or cidr.count("/") != 1:
        raise ValueError("bad cidr")
    addr, pfx = cidr.split("/")
    p = _num(pfx, 2)
    if p > 32:
        raise ValueError("prefix too long")
    ip = ip_to_int(addr)
    host_mask = (1 << (32 - p)) - 1
    first = ip & ~host_mask & 0xFFFFFFFF
    return first, first | host_mask


def cidr_contains(cidr, ip):
    first, last = cidr_range(cidr)
    return first <= ip_to_int(ip) <= last
