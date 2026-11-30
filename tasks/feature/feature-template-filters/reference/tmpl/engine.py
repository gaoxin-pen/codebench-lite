import re

from .errors import TemplateError, UnknownFilterError
from .filters import BUILTIN

TAG = re.compile(r"\{\{(.*?)\}\}")
FILTER = re.compile(r'^\s*([A-Za-z_]\w*)\s*(?::\s*"([^"]*)")?\s*$')
_MISSING = object()


def lookup(ctx, path):
    """Resolve a dotted path like 'user.name' through nested dicts."""
    value = ctx
    for part in path.split("."):
        if isinstance(value, dict) and part in value:
            value = value[part]
        else:
            raise TemplateError("missing variable: %s" % path)
    return value


def _eval_tag(body, ctx, table):
    parts = body.split("|")
    path = parts[0].strip()
    specs = []
    for raw in parts[1:]:
        m = FILTER.match(raw)
        if not m:
            raise TemplateError("bad filter syntax: %r" % raw)
        name, arg = m.group(1), m.group(2)
        if name not in table:
            raise UnknownFilterError(name)
        specs.append((name, arg))
    try:
        value = lookup(ctx, path)
    except TemplateError:
        if not specs:
            raise
        value = _MISSING
    for name, arg in specs:
        if value is _MISSING and name != "default":
            raise TemplateError("missing variable: %s" % path)
        if name == "default" and value is _MISSING:
            value = None
        value = table[name](value) if arg is None else table[name](value, arg)
    if value is _MISSING:
        raise TemplateError("missing variable: %s" % path)
    return str(value)


def render(template, ctx, filters=None):
    table = dict(BUILTIN)
    table.update(filters or {})
    return TAG.sub(lambda m: _eval_tag(m.group(1), ctx, table), template)
