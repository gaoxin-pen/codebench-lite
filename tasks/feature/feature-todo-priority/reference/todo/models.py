def check_priority(priority):
    if type(priority) is not int or not 1 <= priority <= 5:
        raise ValueError("priority must be an int between 1 and 5")
    return priority


class Todo:
    """A single todo item."""

    def __init__(self, id, title, done=False, priority=3):
        self.id = id
        self.title = title
        self.done = done
        self.priority = priority

    def to_dict(self):
        return {"id": self.id, "title": self.title, "done": self.done,
                "priority": self.priority}

    @classmethod
    def from_dict(cls, row):
        return cls(row["id"], row["title"], row.get("done", False), row.get("priority", 3))
