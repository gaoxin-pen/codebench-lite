"""Built-in filters: ``fn(value, *args) -> value``.

Escaping rules (autoescape is on by default):

* ``SafeString`` marks text that is already HTML and must not be escaped
  again.
* ``escape`` returns a ``SafeString``; escaping a value that is already a
  ``SafeString`` leaves it untouched (no double escaping).
* ``safe`` marks a value as ``SafeString`` without changing it.
* The text filters ``upper``, ``lower``, ``trim`` and ``title`` keep
  safeness: given a ``SafeString`` they return a ``SafeString``, given a plain
  string a plain string.
* ``default`` replaces ``None``, missing values and the empty string only
  (``0`` and ``False`` are kept).
* ``title`` upper-cases the first character of every whitespace-separated
  word and lower-cases the rest (``"o'neil sam"`` -> ``"O'neil Sam"``).
* ``truncate:n`` returns the text unchanged if it has at most ``n``
  characters, otherwise its first ``n - 3`` characters followed by ``...`` so
  that the result has exactly ``n`` characters (``n >= 3``).
* ``length`` is the number of items; ``None`` and missing values have length 0.
"""

import re

from .context import MISSING


class SafeString(str):
    pass


def escape_html(text):
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )


def keeps_safe(fn):
    def wrapper(value, *args):
        result = fn(str(value), *args)
        return SafeString(result) if isinstance(value, SafeString) else result

    wrapper.__name__ = fn.__name__
    return wrapper


def f_escape(value):
    if isinstance(value, SafeString):
        return value
    return SafeString(escape_html(str(value)))


def f_safe(value):
    return SafeString(str(value))


def f_default(value, fallback=""):
    if value is MISSING or value is None or value == "":
        return fallback
    return value


def f_join(value, sep=""):
    return sep.join(str(v) for v in value)


def f_length(value):
    if value is None or value is MISSING:
        return 0
    return len(value)


def f_truncate(value, n=80):
    text = str(value)
    return text if len(text) <= n else text[: n - 3] + "..."


@keeps_safe
def f_upper(value):
    return value.upper()


@keeps_safe
def f_lower(value):
    return value.lower()


@keeps_safe
def f_trim(value):
    return value.strip()


@keeps_safe
def f_title(value):
    return re.sub(r"\S+", lambda m: m.group()[:1].upper() + m.group()[1:].lower(), value)


BUILTINS = {
    "escape": f_escape,
    "safe": f_safe,
    "default": f_default,
    "join": f_join,
    "length": f_length,
    "upper": f_upper,
    "lower": f_lower,
    "trim": f_trim,
    "title": f_title,
    "truncate": f_truncate,
}
