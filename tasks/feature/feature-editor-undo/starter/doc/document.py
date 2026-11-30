from .commands import Delete, Insert
from .errors import PositionError


class Document:
    """Mutable text buffer."""

    def __init__(self, text=""):
        self._text = text

    @property
    def text(self):
        return self._text

    def insert(self, pos, text):
        if not 0 <= pos <= len(self._text):
            raise PositionError("bad position %r" % (pos,))
        self._text = Insert(pos, text).apply(self._text)

    def delete(self, start, end):
        if not 0 <= start <= end <= len(self._text):
            raise PositionError("bad range %r..%r" % (start, end))
        self._text = Delete(start, end).apply(self._text)

    def append(self, text):
        self.insert(len(self._text), text)
