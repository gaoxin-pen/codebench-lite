def build_order(deps):
    """Deterministic topological order (smallest available name first); ValueError on cycle."""
    raise NotImplementedError


def affected_by(deps, changed):
    """Sorted list of `changed` and everything that transitively depends on it."""
    raise NotImplementedError
