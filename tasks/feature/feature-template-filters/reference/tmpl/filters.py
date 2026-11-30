"""Built-in filters: a dict mapping filter name to a callable."""

from .errors import TemplateError


def _default(value, arg=None):
    if arg is None:
        raise TemplateError("default needs an argument")
    if value is None or value == "":
        return arg
    return value


BUILTIN = {
    "upper": lambda v: str(v).upper(),
    "lower": lambda v: str(v).lower(),
    "trim": lambda v: str(v).strip(),
    "length": lambda v: len(v),
    "default": _default,
}
