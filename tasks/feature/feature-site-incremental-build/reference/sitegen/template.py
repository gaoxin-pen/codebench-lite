"""Template engine.

Syntax
  {{ path }}            value of a dotted path, HTML-escaped (None -> "")
  {{ path|safe }}       the same, not escaped
  {% include "name" %}  the template ``name`` (a key of the source file map,
                        e.g. "partials/nav.html"), rendered with the current scope
  {% for x in path %}...{% endfor %}
  {% if path %}...{% else %}...{% endif %}     ("not path" negates)

A path starts with a name looked up in the scope (a dict) and continues with
``.key`` segments (dict keys or list indexes); anything missing is None.
Templates are rendered by ``render(name, loader, scope)`` where
``loader(name)`` returns the template text or raises ``TemplateError``.
"""

from __future__ import annotations

import html
import re

from .errors import TemplateError

MAX_INCLUDE_DEPTH = 8
_TOKEN = re.compile(r"(\{\{.*?\}\}|\{%.*?%\})", re.S)


class Text:
    def __init__(self, text):
        self.text = text


class Var:
    def __init__(self, path, safe):
        self.path, self.safe = path, safe


class Include:
    def __init__(self, name):
        self.name = name


class For:
    def __init__(self, var, path, body):
        self.var, self.path, self.body = var, path, body


class If:
    def __init__(self, path, negate, then, other):
        self.path, self.negate, self.then, self.other = path, negate, then, other


def parse(source, where="<template>"):
    """Return the list of nodes of ``source``."""
    tokens = [t for t in _TOKEN.split(source) if t != ""]
    nodes, pos = _parse_block(tokens, 0, where, ())
    return nodes


def _parse_block(tokens, pos, where, stop):
    nodes = []
    while pos < len(tokens):
        tok = tokens[pos]
        if tok.startswith("{{"):
            expr = tok[2:-2].strip()
            safe = False
            if expr.endswith("|safe"):
                expr, safe = expr[:-5].strip(), True
            if not expr:
                raise TemplateError(f"{where}: empty expression")
            nodes.append(Var(expr, safe))
            pos += 1
        elif tok.startswith("{%"):
            words = tok[2:-2].split()
            if not words:
                raise TemplateError(f"{where}: empty tag")
            head = words[0]
            if head in stop:
                return nodes, pos
            if head == "include":
                m = re.match(r'^\{%\s*include\s+"([^"]+)"\s*%\}$', tok)
                if not m:
                    raise TemplateError(f"{where}: bad include tag {tok!r}")
                nodes.append(Include(m.group(1)))
                pos += 1
            elif head == "for":
                if len(words) != 4 or words[2] != "in":
                    raise TemplateError(f"{where}: bad for tag {tok!r}")
                body, pos = _parse_block(tokens, pos + 1, where, ("endfor",))
                if pos >= len(tokens):
                    raise TemplateError(f"{where}: unclosed for")
                nodes.append(For(words[1], words[3], body))
                pos += 1
            elif head == "if":
                negate = len(words) == 3 and words[1] == "not"
                if len(words) != 2 and not negate:
                    raise TemplateError(f"{where}: bad if tag {tok!r}")
                then, pos = _parse_block(tokens, pos + 1, where, ("else", "endif"))
                other = []
                if pos < len(tokens) and tokens[pos][2:-2].split()[0] == "else":
                    other, pos = _parse_block(tokens, pos + 1, where, ("endif",))
                if pos >= len(tokens):
                    raise TemplateError(f"{where}: unclosed if")
                nodes.append(If(words[-1], negate, then, other))
                pos += 1
            else:
                raise TemplateError(f"{where}: unknown tag {head!r}")
        else:
            nodes.append(Text(tok))
            pos += 1
    if stop:
        raise TemplateError(f"{where}: missing {stop[-1]}")
    return nodes, pos


def lookup(path, scope):
    parts = path.split(".")
    value = scope.get(parts[0])
    for part in parts[1:]:
        if isinstance(value, dict):
            value = value.get(part)
        elif isinstance(value, (list, tuple)) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        else:
            return None
    return value


def render(name, loader, scope, depth=0):
    if depth > MAX_INCLUDE_DEPTH:
        raise TemplateError(f"{name}: includes nested too deeply (include loop?)")
    nodes = parse(loader(name), name)
    return _render_nodes(nodes, name, loader, scope, depth)


def _render_nodes(nodes, name, loader, scope, depth):
    out = []
    for node in nodes:
        if isinstance(node, Text):
            out.append(node.text)
        elif isinstance(node, Var):
            value = lookup(node.path, scope)
            text = "" if value is None else str(value)
            out.append(text if node.safe else html.escape(text, quote=True))
        elif isinstance(node, Include):
            out.append(render(node.name, loader, scope, depth + 1))
        elif isinstance(node, For):
            items = lookup(node.path, scope) or []
            for item in items:
                inner = dict(scope)
                inner[node.var] = item
                out.append(_render_nodes(node.body, name, loader, inner, depth))
        elif isinstance(node, If):
            truthy = bool(lookup(node.path, scope))
            branch = node.then if truthy != node.negate else node.other
            out.append(_render_nodes(branch, name, loader, scope, depth))
    return "".join(out)


def analyze(name, loader):
    """Static dependency analysis of the include tree rooted at ``name``.

    Returns ``(files, roots)``: the set of template names reached (``name`` itself
    and every ``{% include %}`` in any branch, transitively) and the set of root
    names used by any expression in those templates.
    """
    files, roots = set(), set()

    def root(path):
        return path.split(".")[0]

    def walk(nodes, depth):
        for node in nodes:
            if isinstance(node, Var):
                roots.add(root(node.path))
            elif isinstance(node, Include):
                visit(node.name, depth + 1)
            elif isinstance(node, For):
                roots.add(root(node.path))
                walk(node.body, depth)
            elif isinstance(node, If):
                roots.add(root(node.path))
                walk(node.then, depth)
                walk(node.other, depth)

    def visit(tname, depth):
        if depth > MAX_INCLUDE_DEPTH:
            raise TemplateError(f"{tname}: includes nested too deeply (include loop?)")
        files.add(tname)
        walk(parse(loader(tname), tname), depth)

    visit(name, 0)
    return files, roots
