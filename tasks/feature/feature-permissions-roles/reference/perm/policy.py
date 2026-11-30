from .errors import CycleError
from .matching import matches


class Policy:
    """Roles hold allowed permission patterns; users hold roles."""

    def __init__(self):
        self._allow = {}
        self._deny = {}
        self._parents = {}
        self._users = {}

    def allow(self, role, pattern):
        self._allow.setdefault(role, set()).add(pattern)

    def deny(self, role, pattern):
        self._deny.setdefault(role, set()).add(pattern)

    def assign(self, user, role):
        self._users.setdefault(user, set()).add(role)

    def _ancestors(self, role):
        seen = set()
        stack = [role]
        while stack:
            r = stack.pop()
            if r in seen:
                continue
            seen.add(r)
            stack.extend(self._parents.get(r, ()))
        return seen

    def inherit(self, role, parent):
        if role == parent or role in self._ancestors(parent):
            raise CycleError("%s cannot inherit from %s" % (role, parent))
        self._parents.setdefault(role, set()).add(parent)

    def roles_of(self, user):
        """Directly assigned roles, sorted."""
        return sorted(self._users.get(user, ()))

    def effective_roles(self, user):
        out = set()
        for role in self._users.get(user, ()):
            out |= self._ancestors(role)
        return sorted(out)

    def can(self, user, permission):
        roles = self.effective_roles(user)
        for role in roles:
            for pattern in self._deny.get(role, ()):
                if matches(pattern, permission):
                    return False
        for role in roles:
            for pattern in self._allow.get(role, ()):
                if matches(pattern, permission):
                    return True
        return False
