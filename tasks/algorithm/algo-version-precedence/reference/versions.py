import re

_VERSION = re.compile(r"^([0-9]+)(?:\.([0-9]+))?(?:\.([0-9]+))?(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?\Z")


def _key(text):
    m = _VERSION.match(text.strip())
    if not m:
        raise ValueError(f"invalid version: {text!r}")
    core = tuple(int(g) if g is not None else 0 for g in m.group(1, 2, 3))
    pre = m.group(4)
    if pre is None:
        return core + ((1,),)
    idents = []
    for ident in pre.split("."):
        if ident.isdigit():
            idents.append((0, int(ident), ""))
        else:
            idents.append((1, 0, ident))
    return core + ((0, tuple(idents)),)


def sort_versions(versions):
    keys = [_key(v) for v in versions]
    order = sorted(range(len(versions)), key=lambda i: keys[i])
    return [versions[i] for i in order]
