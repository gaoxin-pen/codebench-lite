from .errors import ConfigError


def parse_config(text):
    """Parse `key = value` lines into a dict of strings.

    - Blank lines and lines whose first non-space character is '#' are ignored.
    - Keys and values are stripped of surrounding whitespace.
    - A line without '=' or with an empty key raises ConfigError with its 1-based line number.
    - When a key appears more than once, the last definition wins.
    """
    result = {}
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
        result[key] = value.strip()
    return result
