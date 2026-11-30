from .matching import matches


class Policy:
    """Roles hold allowed permission patterns; users hold roles."""

    def __init__(self):
        self._allow = {}
        self._users = {}

    def allow(self, role, pattern):
        self._allow.setdefault(role, set()).add(pattern)

    def assign(self, user, role):
        self._users.setdefault(user, set()).add(role)

    def roles_of(self, user):
        """Directly assigned roles, sorted."""
        return sorted(self._users.get(user, ()))

    def can(self, user, permission):
        for role in self._users.get(user, ()):
            for pattern in self._allow.get(role, ()):
                if matches(pattern, permission):
                    return True
        return False
