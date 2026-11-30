class Todo:
    """A single todo item."""

    def __init__(self, id, title, done=False):
        self.id = id
        self.title = title
        self.done = done

    def to_dict(self):
        return {"id": self.id, "title": self.title, "done": self.done}

    @classmethod
    def from_dict(cls, row):
        return cls(row["id"], row["title"], row.get("done", False))
