class Job:
    """State of one scheduled job."""

    def __init__(self, id, name, func, run_at):
        self.id = id
        self.name = name
        self.func = func
        self.run_at = run_at
        self.status = "pending"  # pending | done | failed
        self.result = None
        self.error = None
