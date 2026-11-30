from .models import Todo


class TodoStore:
    """In-memory todo list. Ids start at 1 and are never reused."""

    def __init__(self):
        self._items = {}
        self._next = 1

    def add(self, title):
        if not isinstance(title, str) or not title.strip():
            raise ValueError("title must be a non-empty string")
        todo = Todo(self._next, title.strip())
        self._items[todo.id] = todo
        self._next += 1
        return todo

    def complete(self, id):
        self._items[id].done = True

    def get(self, id):
        return self._items[id]

    def all(self):
        return [self._items[k] for k in sorted(self._items)]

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
