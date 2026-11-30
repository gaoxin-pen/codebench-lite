"""POSIX-style path normalisation without touching the file system."""


def normalize(path):
    """Return the canonical form of `path`.

    * Repeated slashes collapse into one and "." segments are removed.
    * A ".." segment removes the previous segment. In a relative path, ".."
      segments that cannot be resolved are kept at the front ("../../x").
      In an absolute path they cannot go above the root ("/.." is "/").
    * There is no trailing slash, except for the root path "/" itself.
    * An empty result of a relative path is ".".
    """
    absolute = path.startswith("/")
    parts = []
    for segment in path.split("/"):
        if segment in ("", "."):
            continue
        if segment == "..":
            if parts and parts[-1] != "..":
                parts.pop()
            elif not absolute:
                parts.append("..")
            continue
        parts.append(segment)
    joined = "/".join(parts)
    if absolute:
        return "/" + joined
    return joined or "."


def join(base, relative):
    """Join `relative` onto `base` and normalise the result.

    If `relative` is absolute it replaces `base` entirely.
    """
    if relative.startswith("/"):
        return normalize(relative)
    return normalize(base + "/" + relative)
