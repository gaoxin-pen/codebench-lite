"""In-memory tables and the Database facade."""

from __future__ import annotations

from .errors import ExecError


class Table:
    def __init__(self, name, columns):
        if len(set(columns)) != len(columns):
            raise ExecError(f"duplicate column in table {name!r}")
        self.name = name
        self.columns = list(columns)
        self.rows = []

    def index_of(self, column):
        try:
            return self.columns.index(column)
        except ValueError:
            return -1


class Result:
    """Query result: ``columns`` is a list of names (duplicates allowed), ``rows`` a list of tuples."""

    def __init__(self, columns, rows):
        self.columns = list(columns)
        self.rows = [tuple(r) for r in rows]

    def __repr__(self):
        return f"Result({self.columns!r}, {self.rows!r})"


class Database:
    def __init__(self):
        self._tables = {}

    def create_table(self, name, columns):
        name = name.lower()
        if name in self._tables:
            raise ExecError(f"table {name!r} already exists")
        self._tables[name] = Table(name, [c.lower() for c in columns])

    def insert(self, name, *rows):
        """Insert rows (sequences of int, str or None). None is stored as is."""
        table = self.table(name)
        for row in rows:
            if len(row) != len(table.columns):
                raise ExecError(f"table {table.name!r} expects {len(table.columns)} values, got {len(row)}")
            table.rows.append(tuple(row))

    def table(self, name):
        try:
            return self._tables[name.lower()]
        except KeyError:
            raise ExecError(f"no such table: {name!r}") from None

    def execute(self, sql):
        from .executor import run
        from .parser import parse
        from .planner import plan

        return run(plan(parse(sql), self))
