from .blocks import parse
from .inline import inline


def _list(lst):
    tag = "ol" if lst.ordered else "ul"
    lines = ["<%s>" % tag]
    for text, child in lst.items:
        if not child:
            lines.append("<li>%s</li>" % inline(text))
        else:
            lines.append("<li>%s" % inline(text))
            lines.extend(_list(c) for c in child)
            lines.append("</li>")
    lines.append("</%s>" % tag)
    return "\n".join(lines)


def render(text):
    out = []
    for block in parse(text):
        if block[0] == "heading":
            out.append("<h%d>%s</h%d>" % (block[1], inline(block[2]), block[1]))
        elif block[0] == "list":
            out.append(_list(block[1]))
        else:
            out.append("<p>%s</p>" % inline(block[1]))
    return "\n".join(out)
