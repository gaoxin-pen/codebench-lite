"""Build an AST from tokens."""

from .errors import TemplateSyntaxError
from .expr import parse_condition
from .nodes import For, If, Text, Var


def _split_filters(text):
    """``name|default:"x y"|upper`` -> (path, [(filter, [args])])."""
    parts, buf, quoted = [], [], False
    for ch in text:
        if ch == '"':
            quoted = not quoted
        if ch == "|" and not quoted:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    calls = []
    for raw in parts[1:]:
        name, _, arg = raw.strip().partition(":")
        calls.append((name.strip(), [arg.strip()] if arg else []))
    return parts[0].strip(), calls


def parse(tokens, autoescape):
    pos = 0

    def block(stop):
        nonlocal pos
        nodes = []
        while pos < len(tokens):
            kind, text = tokens[pos]
            if kind == "text":
                nodes.append(Text(text))
                pos += 1
            elif kind == "var":
                path, calls = _split_filters(text)
                nodes.append(Var(path, calls, autoescape))
                pos += 1
            else:
                word = text.split(None, 1)[0] if text else ""
                if word in stop:
                    return nodes, word
                pos += 1
                rest = text[len(word):].strip()
                if word == "if":
                    nodes.append(parse_if(rest))
                elif word == "for":
                    nodes.append(parse_for(rest))
                else:
                    raise TemplateSyntaxError("unexpected tag %r" % word)
        if stop:
            raise TemplateSyntaxError("missing %s" % "/".join(sorted(stop)))
        return nodes, None

    def parse_if(rest):
        nonlocal pos
        branches, else_body = [], []
        cond = parse_condition(rest)
        while True:
            body, word = block({"elif", "else", "endif"})
            branches.append((cond, body))
            tag = tokens[pos][1]
            pos += 1
            if word == "elif":
                cond = parse_condition(tag[len("elif"):].strip())
            elif word == "else":
                else_body, _ = block({"endif"})
                pos += 1
                break
            else:
                break
        return If(branches, else_body)

    def parse_for(rest):
        nonlocal pos
        pieces = rest.split(None, 2)
        if len(pieces) != 3 or pieces[1] != "in":
            raise TemplateSyntaxError("bad for tag %r" % rest)
        body, word = block({"else", "endfor"})
        pos += 1
        else_body = []
        if word == "else":
            else_body, _ = block({"endfor"})
            pos += 1
        return For(pieces[0], pieces[2], body, else_body)

    nodes, _ = block(set())
    return nodes
