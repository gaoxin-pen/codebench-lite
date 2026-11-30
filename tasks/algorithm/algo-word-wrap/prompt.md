Implement `wrap_text(text, width)` in `wrap.py`. It returns a list of lines (strings without newline characters).

- Split `text` into words on any whitespace (as `str.split()` does); all original whitespace, including newlines and repeated spaces, is discarded.
- Fill lines greedily: put words on the current line separated by single spaces as long as the line length stays `<= width`; otherwise start a new line.
- A word longer than `width` is not split: it goes on a line of its own (that line is longer than `width`). Words before and after it start/continue on other lines.
- Text with no words returns `[]`.
- Raise `ValueError` if `width < 1`.

Example: `wrap_text("the quick brown fox", 9)` -> `["the quick", "brown fox"]`.
