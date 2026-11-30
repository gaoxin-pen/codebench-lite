import re

HEADING = re.compile(r"^(#{1,6}) +(.*?)\s*$")
ITEM = re.compile(r"^( *)([-*]|\d+\.) +(.*?)\s*$")


class _List:
    def __init__(self, indent, ordered):
        self.indent = indent
        self.ordered = ordered
        self.items = []  # each item: [text, list_of_child_lists]


def parse(text):
    """Split text into blocks.

    Returns a list of ("heading", level, text), ("paragraph", text) and
    ("list", _List).
    """
    blocks = []
    para = []
    stack = []

    def flush():
        if para:
            blocks.append(("paragraph", " ".join(para)))
            del para[:]

    for line in text.split("\n"):
        m = HEADING.match(line)
        it = None if m else ITEM.match(line)
        if it:
            flush()
            indent = len(it.group(1))
            ordered = it.group(2)[0].isdigit()
            item = [it.group(3), []]
            if not stack:
                lst = _List(indent, ordered)
                blocks.append(("list", lst))
                stack.append(lst)
            else:
                while len(stack) > 1 and stack[-1].indent > indent:
                    stack.pop()
                top = stack[-1]
                if indent > top.indent:
                    lst = _List(indent, ordered)
                    top.items[-1][1].append(lst)
                    stack.append(lst)
                else:
                    lst = top
            lst.items.append(item)
            continue
        del stack[:]
        if m:
            flush()
            blocks.append(("heading", len(m.group(1)), m.group(2)))
        elif not line.strip():
            flush()
        else:
            para.append(line.strip())
    flush()
    return blocks
