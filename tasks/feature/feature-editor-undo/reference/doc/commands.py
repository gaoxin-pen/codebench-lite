class Insert:
    """Insert `text` at `pos`."""

    def __init__(self, pos, text):
        self.pos = pos
        self.text = text

    def apply(self, current):
        return current[:self.pos] + self.text + current[self.pos:]

    def invert(self, before):
        return Delete(self.pos, self.pos + len(self.text))


class Delete:
    """Delete the range [start, end)."""

    def __init__(self, start, end):
        self.start = start
        self.end = end

    def apply(self, current):
        return current[:self.start] + current[self.end:]

    def invert(self, before):
        return Insert(self.start, before[self.start:self.end])
