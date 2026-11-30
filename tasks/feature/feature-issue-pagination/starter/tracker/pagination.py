class Page:
    """One page of results plus cursors to its neighbours."""

    def __init__(self, items, next_cursor=None, prev_cursor=None):
        self.items = items
        self.next_cursor = next_cursor
        self.prev_cursor = prev_cursor
