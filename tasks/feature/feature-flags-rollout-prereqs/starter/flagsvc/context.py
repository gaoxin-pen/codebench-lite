"""Evaluation context: who is asking."""

from __future__ import annotations


class Context:
    """``Context(user_id="u1", country="DE", age=31)``.

    ``user_id`` is just another attribute (``ctx.get("user_id")``).  Attribute
    names are case-sensitive; a missing attribute is ``None``.
    """

    def __init__(self, user_id=None, **attrs):
        self._attrs = dict(attrs)
        if user_id is not None:
            self._attrs["user_id"] = user_id

    def get(self, name):
        return self._attrs.get(name)

    def __repr__(self):
        return f"Context({self._attrs!r})"
