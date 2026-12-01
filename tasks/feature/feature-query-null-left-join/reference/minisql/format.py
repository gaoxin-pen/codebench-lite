"""Plain-text rendering of query results."""

from __future__ import annotations


def format_table(result):
    """Render a Result as a text table.

    Header line, a separator line (dashes joined by ``-+-``) and one line per
    row.  Cells are ``str(value)`` (``NULL`` for None) left-justified to the column width, joined by
    `` | ``, and every line has its trailing spaces removed.
    """
    cells = [["NULL" if v is None else str(v) for v in row] for row in result.rows]
    widths = [len(name) for name in result.columns]
    for row in cells:
        for i, text in enumerate(row):
            widths[i] = max(widths[i], len(text))

    def line(parts):
        return " | ".join(p.ljust(w) for p, w in zip(parts, widths)).rstrip()

    out = [line(result.columns), "-+-".join("-" * w for w in widths)]
    out += [line(row) for row in cells]
    return "\n".join(out)
