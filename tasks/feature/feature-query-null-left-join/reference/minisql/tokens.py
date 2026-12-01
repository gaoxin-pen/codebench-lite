"""Tokenizer.

Keywords are case-insensitive and are reported upper-cased; identifiers are
case-insensitive and are reported lower-cased; string literals keep their case.
"""

from __future__ import annotations

from collections import namedtuple

from .errors import ParseError

Token = namedtuple("Token", "kind value pos")  # kind: KW IDENT INT STR OP EOF

KEYWORDS = {
    "SELECT", "FROM", "WHERE", "GROUP", "BY", "ORDER", "ASC", "DESC", "LIMIT",
    "JOIN", "INNER", "LEFT", "OUTER", "ON", "AS", "AND", "OR", "NOT", "IS", "NULL", "HAVING", "IN",
}

TWO_CHAR_OPS = ("<=", ">=", "!=", "<>")
ONE_CHAR_OPS = "=<>+-*/,().;"


def tokenize(text):
    tokens = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
        elif ch.isdigit():
            j = i
            while j < n and text[j].isdigit():
                j += 1
            tokens.append(Token("INT", int(text[i:j]), i))
            i = j
        elif ch.isalpha() or ch == "_":
            j = i
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            word = text[i:j]
            if word.upper() in KEYWORDS:
                tokens.append(Token("KW", word.upper(), i))
            else:
                tokens.append(Token("IDENT", word.lower(), i))
            i = j
        elif ch == "'":
            j = i + 1
            chars = []
            while True:
                if j >= n:
                    raise ParseError("unterminated string literal", i)
                if text[j] == "'":
                    if j + 1 < n and text[j + 1] == "'":
                        chars.append("'")
                        j += 2
                        continue
                    break
                chars.append(text[j])
                j += 1
            tokens.append(Token("STR", "".join(chars), i))
            i = j + 1
        elif text[i:i + 2] in TWO_CHAR_OPS:
            op = text[i:i + 2]
            tokens.append(Token("OP", "!=" if op == "<>" else op, i))
            i += 2
        elif ch in ONE_CHAR_OPS:
            tokens.append(Token("OP", ch, i))
            i += 1
        else:
            raise ParseError(f"unexpected character {ch!r}", i)
    tokens.append(Token("EOF", None, n))
    return tokens
