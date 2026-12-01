"""Variable scopes for rendering.

A ``Context`` is a stack of dicts. ``lookup`` searches from the innermost
scope outwards. ``set`` always writes to the *innermost* scope, so a binding
made inside ``push()`` / ``pop()`` disappears again at ``pop()`` and never
changes a variable of the same name in an outer scope.
"""

MISSING = object()


class Context:
    def __init__(self, data=None):
        # the caller's dict is never modified
        self.scopes = [dict(data or {})]

    def push(self):
        self.scopes.append({})

    def pop(self):
        if len(self.scopes) == 1:
            raise RuntimeError("cannot pop the root scope")
        self.scopes.pop()

    def set(self, name, value):
        self.scopes[-1][name] = value

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return MISSING

    def resolve(self, path):
        """Resolve a dotted path such as ``user.addresses.0.city``.

        Each step tries a mapping key, then an integer list index, then an
        attribute. Anything that cannot be resolved gives ``MISSING``.
        """
        head, *rest = path.split(".")
        value = self.lookup(head)
        for part in rest:
            if value is MISSING:
                return MISSING
            if isinstance(value, dict):
                value = value.get(part, MISSING)
            elif isinstance(value, (list, tuple)) and part.isdigit():
                idx = int(part)
                value = value[idx] if idx < len(value) else MISSING
            else:
                value = getattr(value, part, MISSING)
        return value
