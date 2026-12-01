"""Front matter: an optional block at the top of a content file.

    ---
    title: Hello
    date: 2024-03-09
    tags: Python, news
    draft: true
    layout: post
    ---
    body...

The block starts on the very first line with ``---`` and ends at the next
line that is exactly ``---``.  Every line inside is ``key: value`` (the value is
stripped and may be empty); blank lines are ignored.
"""

from __future__ import annotations

import re

from .errors import FrontMatterError

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def split(text, where="<text>"):
    """Return (meta dict of raw strings, body)."""
    lines = text.split("\n")
    if not lines or lines[0].rstrip() != "---":
        return {}, text
    meta = {}
    for i in range(1, len(lines)):
        line = lines[i].rstrip()
        if line == "---":
            return meta, "\n".join(lines[i + 1:])
        if not line.strip():
            continue
        key, sep, value = line.partition(":")
        key = key.strip()
        if not sep or not key:
            raise FrontMatterError(f"{where}: bad front matter line {line!r}")
        meta[key] = value.strip()
    raise FrontMatterError(f"{where}: front matter is not closed")


def parse_tags(raw):
    """``"Python, news, python"`` -> ``["news", "python"]`` (lower-cased, unique, sorted)."""
    return sorted({t.strip().lower() for t in raw.split(",") if t.strip()})


def parse_bool(raw, where):
    if raw.lower() in ("true", "yes"):
        return True
    if raw.lower() in ("false", "no", ""):
        return False
    raise FrontMatterError(f"{where}: expected true or false, got {raw!r}")


def parse_date(raw, where):
    if not _DATE.match(raw):
        raise FrontMatterError(f"{where}: date must look like YYYY-MM-DD, got {raw!r}")
    return raw
