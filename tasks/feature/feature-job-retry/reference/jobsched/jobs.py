class Job:
    """State of one scheduled job."""

    def __init__(self, id, name, func, run_at, retries=0, backoff=1):
        self.id = id
        self.name = name
        self.func = func
        self.run_at = run_at
        self.retries = retries
        self.backoff = backoff
        self.attempts = 0
        self.status = "pending"  # pending | done | failed | cancelled
        self.result = None
        self.error = None
