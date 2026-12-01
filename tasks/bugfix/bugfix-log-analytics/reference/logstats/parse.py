"""Parse ``<ts> <LEVEL> <service> <message...>`` lines into events."""

from .event import LEVELS, Event

ALIASES = {"WARNING": "WARN", "ERR": "ERROR"}


def parse_lines(lines, errors=None):
    """Lazily yield an ``Event`` for every well-formed line.

    ``seq`` is the 0-based index of the line in ``lines`` (malformed lines
    count too). Levels are case-insensitive and ``WARNING`` / ``ERR`` are
    accepted as ``WARN`` / ``ERROR``; events always carry the canonical
    upper-case level. Malformed lines (fewer than four fields, a timestamp that is
    not an integer, or an unknown level) are skipped; their indexes are
    appended to ``errors`` if a list is given.
    """
    for seq, line in enumerate(lines):
        parts = line.rstrip("\n").split(None, 3)
        level = ALIASES.get(parts[1].upper(), parts[1].upper()) if len(parts) > 1 else None
        if len(parts) < 4 or level not in LEVELS:
            if errors is not None:
                errors.append(seq)
            continue
        try:
            ts = int(parts[0])
        except ValueError:
            if errors is not None:
                errors.append(seq)
            continue
        yield Event(ts, level, parts[2], parts[3], seq)
