from .models import Todo, check_priority


class TodoStore:
    """In-memory todo list. Ids start at 1 and are never reused."""

    def __init__(self):
        self._items = {}
        self._next = 1

    def add(self, title, priority=3):
        if not isinstance(title, str) or not title.strip():
            raise ValueError("title must be a non-empty string")
        check_priority(priority)
        todo = Todo(self._next, title.strip(), priority=priority)
        self._items[todo.id] = todo
        self._next += 1
        return todo

    def complete(self, id):
        self._items[id].done = True

    def set_priority(self, id, priority):
        todo = self._items[id]
        check_priority(priority)
        todo.priority = priority

    def get(self, id):
        return self._items[id]

    def all(self, sort_by_priority=False):
        items = [self._items[k] for k in sorted(self._items)]
        if sort_by_priority:
            items.sort(key=lambda t: (t.priority, t.id))
        return items

    def dump(self):
        return [t.to_dict() for t in self.all()]

    @classmethod
    def load(cls, rows):
        store = cls()
        for row in rows:
            todo = Todo.from_dict(row)
            store._items[todo.id] = todo
            store._next = max(store._next, todo.id + 1)
        return store
