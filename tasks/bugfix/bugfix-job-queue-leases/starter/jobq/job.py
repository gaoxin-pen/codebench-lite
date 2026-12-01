from dataclasses import dataclass, field


@dataclass
class Job:
    id: str
    seq: int  # global enqueue order, never changes
    payload: object
    priority: int = 0
    max_attempts: int = 3
    depends_on: tuple = ()
    available_at: int = 0
    # pending | running | done | dead
    state: str = "pending"
    attempts: int = 0
    worker: str = None
    lease_expires: int = None
    history: list = field(default_factory=list)
