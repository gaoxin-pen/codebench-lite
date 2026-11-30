from .commands import Delete, Insert
from .errors import GroupError, PositionError


class Document:
    """Mutable text buffer with undo/redo."""

    def __init__(self, text="", max_history=None):
        if max_history is not None and (type(max_history) is not int or max_history < 1):
            raise ValueError("max_history must be None or an int >= 1")
        self._text = text
        self._max = max_history
        self._undo = []   # each step: list of (forward, inverse)
        self._redo = []
        self._depth = 0
        self._open = []

    @property
    def text(self):
        return self._text

    @property
    def can_undo(self):
        return bool(self._undo)

    @property
    def can_redo(self):
        return bool(self._redo)

    def _record(self, cmd):
        before = self._text
        inverse = cmd.invert(before)
        self._text = cmd.apply(before)
        del self._redo[:]
        if self._depth:
            self._open.append((cmd, inverse))
        else:
            self._push([(cmd, inverse)])

    def _push(self, step):
        self._undo.append(step)
        if self._max is not None and len(self._undo) > self._max:
            del self._undo[:len(self._undo) - self._max]

    def insert(self, pos, text):
        if not 0 <= pos <= len(self._text):
            raise PositionError("bad position %r" % (pos,))
        if text:
            self._record(Insert(pos, text))

    def delete(self, start, end):
        if not 0 <= start <= end <= len(self._text):
            raise PositionError("bad range %r..%r" % (start, end))
        if end > start:
            self._record(Delete(start, end))

    def append(self, text):
        self.insert(len(self._text), text)

    def begin_group(self):
        self._depth += 1

    def end_group(self):
        if self._depth == 0:
            raise GroupError("no open group")
        self._depth -= 1
        if self._depth == 0 and self._open:
            step, self._open = self._open, []
            self._push(step)

    def undo(self):
        if self._depth:
            raise GroupError("cannot undo inside a group")
        if not self._undo:
            return False
        step = self._undo.pop()
        for _fwd, inv in reversed(step):
            self._text = inv.apply(self._text)
        self._redo.append(step)
        return True

    def redo(self):
        if self._depth:
            raise GroupError("cannot redo inside a group")
        if not self._redo:
            return False
        step = self._redo.pop()
        for fwd, _inv in step:
            self._text = fwd.apply(self._text)
        self._undo.append(step)
        return True
