from .errors import ConfigError, CycleError


def _tokenize(value, lineno):
    """Split a raw value into ("lit", text) and ("ref", name) tokens."""
    tokens, buf, i, n = [], [], 0, len(value)
    while i < n:
        ch = value[i]
        nxt = value[i + 1] if i + 1 < n else ""
        if ch == "$" and nxt == "$":
            buf.append("$")
            i += 2
        elif ch == "$" and nxt == "{":
            end = value.find("}", i + 2)
            if end == -1:
                raise ConfigError("unterminated '${'", line=lineno)
            name = value[i + 2:end]
            if not name or any(c.isspace() for c in name):
                raise ConfigError(f"invalid variable name {name!r}", line=lineno)
            if buf:
                tokens.append(("lit", "".join(buf)))
                buf = []
            tokens.append(("ref", name))
            i = end + 1
        else:
            buf.append(ch)
            i += 1
    if buf:
        tokens.append(("lit", "".join(buf)))
    return tokens


def parse_config(text, env=None):
    """Parse `key = value` lines into a dict of strings, expanding ${name} references.

    - Blank lines and lines whose first non-space character is '#' are ignored.
    - Keys and values are stripped of surrounding whitespace.
    - A line without '=' or with an empty key raises ConfigError with its 1-based line number.
    - When a key appears more than once, the last definition wins.
    """
    env = env or {}
    defs = {}
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise ConfigError("expected 'key = value'", line=lineno)
        key, _, value = line.partition("=")
        key = key.strip()
        if not key:
            raise ConfigError("empty key", line=lineno)
        defs[key] = (value.strip(), lineno)

    tokens = {key: _tokenize(value, lineno) for key, (value, lineno) in defs.items()}
    resolved, visiting = {}, set()

    def resolve(key):
        if key in resolved:
            return resolved[key]
        lineno = defs[key][1]
        if key in visiting:
            raise CycleError(f"reference cycle through {key!r}", line=lineno)
        visiting.add(key)
        parts = []
        for kind, val in tokens[key]:
            if kind == "lit":
                parts.append(val)
            elif val in defs:
                parts.append(resolve(val))
            elif val in env:
                parts.append(env[val])
            else:
                raise ConfigError(f"unknown variable {val!r}", line=lineno)
        visiting.discard(key)
        resolved[key] = "".join(parts)
        return resolved[key]

    for key in defs:
        resolve(key)
    return {key: resolved[key] for key in defs}
