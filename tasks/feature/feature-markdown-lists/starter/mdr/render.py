from .blocks import parse
from .inline import inline


def render(text):
    out = []
    for block in parse(text):
        if block[0] == "heading":
            out.append("<h%d>%s</h%d>" % (block[1], inline(block[2]), block[1]))
        else:
            out.append("<p>%s</p>" % inline(block[1]))
    return "\n".join(out)
