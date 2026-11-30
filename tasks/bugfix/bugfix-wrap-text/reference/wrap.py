"""Greedy word wrapping for plain text."""


def wrap(text, width):
    """Wrap `text` into a list of lines no longer than `width` characters.

    Words are separated by any run of whitespace (spaces, tabs, newlines) and
    are re-joined with a single space. Words are packed greedily: a word goes
    on the current line if the line then still has at most `width` characters.
    A word that is longer than `width` is put on a line of its own, unbroken.

    Empty or whitespace-only text gives an empty list.
    Raises ValueError if `width` is smaller than 1.
    """
    if width < 1:
        raise ValueError("width must be at least 1")
    lines = []
    current = ""
    for word in text.split():
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= width:
            current += " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def indent_block(lines, prefix="    "):
    """Return `lines` with `prefix` added to every non-empty line."""
    return [prefix + line if line else line for line in lines]
