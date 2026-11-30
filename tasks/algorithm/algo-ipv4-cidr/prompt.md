Implement three functions in `cidr.py`.

`ip_to_int(text)` converts a dotted IPv4 address to its 32-bit integer value (`"1.2.3.4"` -> `16909060`). The text must be exactly four decimal parts separated by single dots; each part is 1 to 3 ASCII digits with value 0..255 and no leading zeros (`"0"` is fine, `"01"` is not). No whitespace, signs or other characters are allowed. Otherwise raise `ValueError`.

`cidr_range(cidr)` takes `"a.b.c.d/p"` where `p` is a prefix length written as ASCII digits with value 0..32 (no sign, no leading zeros except `"0"` itself). It returns `(first, last)`: the integer values of the lowest and highest address in the block. Host bits set in the given address are ignored (`"10.1.2.3/24"` is the block `10.1.2.0` .. `10.1.2.255`). Invalid input raises `ValueError`.

`cidr_contains(cidr, ip)` returns `True` if the address `ip` (dotted text) lies in the block. Invalid input in either argument raises `ValueError`.
