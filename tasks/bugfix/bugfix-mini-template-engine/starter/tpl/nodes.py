"""AST nodes. ``render(ctx, filters)`` returns a string."""

from .context import MISSING
from .errors import TemplateSyntaxError
from .expr import eval_condition, eval_operand
from .filters import SafeString, escape_html


class Text:
    def __init__(self, text):
        self.text = text

    def render(self, ctx, filters):
        return self.text


def render_all(nodes, ctx, filters):
    return "".join(n.render(ctx, filters) for n in nodes)


class Var:
    def __init__(self, path, calls, autoescape):
        self.path = path
        self.calls = calls  # [(filter_name, [arg_text, ...]), ...]
        self.autoescape = autoescape

    def render(self, ctx, filters):
        value = eval_operand(self.path, ctx)
        for name, args in self.calls:
            if name not in filters:
                raise TemplateSyntaxError("unknown filter %r" % name)
            value = filters[name](value, *[eval_operand(a, ctx) for a in args])
        if value is None or value is MISSING:
            return ""
        if isinstance(value, SafeString):
            return str(value)
        text = str(value)
        return escape_html(text) if self.autoescape else text


class If:
    def __init__(self, branches, else_body):
        self.branches = branches  # [(condition_tree, [nodes]), ...]
        self.else_body = else_body

    def render(self, ctx, filters):
        for cond, body in self.branches:
            if eval_condition(cond, ctx):
                return render_all(body, ctx, filters)
        return render_all(self.else_body, ctx, filters)


class For:
    """``{% for x in seq %}``; the optional ``else`` body renders when ``seq``
    is empty or missing. ``seq`` may be any iterable, including a generator.

    Inside the body ``loop`` is a dict with ``index`` (1-based), ``index0``,
    ``first``, ``last`` and ``length`` of the loop that is currently running.
    """

    def __init__(self, var, seq, body, else_body):
        self.var = var
        self.seq = seq
        self.body = body
        self.else_body = else_body

    def render(self, ctx, filters):
        seq = eval_operand(self.seq, ctx)
        if seq is None:
            seq = []
        if not seq:
            return render_all(self.else_body, ctx, filters)
        items = list(seq)
        out = []
        for i, item in enumerate(items):
            ctx.push()
            ctx.set(self.var, item)
            ctx.set(
                "loop",
                {
                    "index": i + 1,
                    "index0": i,
                    "first": i == 0,
                    "last": i == len(items) - 1,
                    "length": len(items),
                },
            )
            out.append(render_all(self.body, ctx, filters))
            ctx.pop()
        return "".join(out)
