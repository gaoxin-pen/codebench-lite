"""Public entry point.

An ``Engine`` compiles template strings to an AST (cached) and renders them.
Different engines may be configured differently (for example one with
``autoescape=True`` for HTML and one with ``autoescape=False`` for plain
text); a template compiled for one engine must never influence another.
"""

from .context import Context
from .filters import BUILTINS
from .lexer import tokenize
from .nodes import render_all
from .parser import parse


class Engine:
    _cache = {}

    def __init__(self, autoescape=True, filters=None):
        self.autoescape = autoescape
        self.filters = dict(BUILTINS)
        if filters:
            self.filters.update(filters)

    def compile(self, source):
        key = (source, self.autoescape)
        nodes = self._cache.get(key)
        if nodes is None:
            nodes = parse(tokenize(source), self.autoescape)
            self._cache[key] = nodes
        return nodes

    def render(self, source, context=None):
        return render_all(self.compile(source), Context(context), self.filters)
