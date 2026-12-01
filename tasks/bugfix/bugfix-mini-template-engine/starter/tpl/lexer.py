"""Split template source into tokens.

Tokens are ``(kind, text)`` with kind ``text``, ``var`` (``{{ ... }}``) or
``tag`` (``{% ... %}``). Comments (``{# ... #}``) are dropped. The text of
``var`` and ``tag`` tokens is stripped.

Whitespace control: a ``-`` right after the opening delimiter (``{{-``,
``{%-``) removes all whitespace at the end of the preceding text; a ``-``
right before the closing delimiter (``-}}``, ``-%}``) removes all whitespace at
the start of the following text. Both work for variables and tags alike.
"""

import re

from .errors import TemplateSyntaxError

_SPLIT = re.compile(r"(\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\})", re.S)


def tokenize(source):
    items = []  # [kind, text, trim_left, trim_right]
    for piece in _SPLIT.split(source):
        if not piece:
            continue
        if piece.startswith("{{") or piece.startswith("{%"):
            kind = "var" if piece.startswith("{{") else "tag"
            if piece.startswith("{{") and not piece.endswith("}}") or piece.startswith("{%") and not piece.endswith("%}"):
                raise TemplateSyntaxError("unclosed tag")
            inner = piece[2:-2]
            trim_left = inner.startswith("-")
            trim_right = inner.endswith("-") and kind == "tag"
            if trim_left:
                inner = inner[1:]
            if trim_right:
                inner = inner[:-1]
            items.append([kind, inner.strip(), trim_left, trim_right])
        elif piece.startswith("{#"):
            continue
        else:
            if "{{" in piece or "{%" in piece:
                raise TemplateSyntaxError("unclosed tag")
            items.append(["text", piece, False, False])
    for i, item in enumerate(items):
        if item[0] == "text":
            continue
        if item[2] and i > 0 and items[i - 1][0] == "text":
            items[i - 1][1] = items[i - 1][1].rstrip()
        if item[3] and i + 1 < len(items) and items[i + 1][0] == "text":
            items[i + 1][1] = items[i + 1][1].lstrip()
    return [(kind, text) for kind, text, _, _ in items if kind != "text" or text]
