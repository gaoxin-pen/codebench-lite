import re

HEADING = re.compile(r"^(#{1,6}) +(.*?)\s*$")


def parse(text):
    """Split text into blocks.

    Returns a list of ("heading", level, text) and ("paragraph", text).
    Consecutive text lines form one paragraph (stripped, joined by a space);
    blank lines and headings end a paragraph.
    """
    blocks = []
    para = []

    def flush():
        if para:
            blocks.append(("paragraph", " ".join(para)))
            del para[:]

    for line in text.split("\n"):
        m = HEADING.match(line)
        if m:
            flush()
            blocks.append(("heading", len(m.group(1)), m.group(2)))
        elif not line.strip():
            flush()
        else:
            para.append(line.strip())
    flush()
    return blocks
