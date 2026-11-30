import re

from .errors import TemplateError

TAG = re.compile(r"\{\{(.*?)\}\}")


def lookup(ctx, path):
    """Resolve a dotted path like 'user.name' through nested dicts."""
    value = ctx
    for part in path.split("."):
        if isinstance(value, dict) and part in value:
            value = value[part]
        else:
            raise TemplateError("missing variable: %s" % path)
    return value


def render(template, ctx):
    """Replace every {{ path }} with str() of the looked-up value."""
    return TAG.sub(lambda m: str(lookup(ctx, m.group(1).strip())), template)
