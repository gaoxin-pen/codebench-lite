from .errors import CycleError, FormulaError
from .formula import evaluate, parse


class Sheet:
    """Cells hold a literal integer ("42") or a formula ("=A1+2").

    Today get() recomputes every formula it needs on each call and raises
    CycleError when it meets a cycle. `evaluations` counts formula evaluations.
    """

    def __init__(self):
        self._raw = {}
        self._parsed = {}
        self.evaluations = 0

    def set(self, name, raw):
        raw = str(raw)
        if raw == "":
            self._raw.pop(name, None)
            self._parsed.pop(name, None)
            return
        if raw.startswith("="):
            self._parsed[name] = parse(raw[1:])
        else:
            try:
                int(raw)
            except ValueError:
                raise FormulaError("not an integer: %r" % raw) from None
            self._parsed.pop(name, None)
        self._raw[name] = raw

    def raw(self, name):
        return self._raw.get(name, "")

    def get(self, name, _seen=()):
        if name in _seen:
            raise CycleError(name)
        raw = self._raw.get(name)
        if raw is None:
            return 0
        if name not in self._parsed:
            return int(raw)
        self.evaluations += 1
        return evaluate(self._parsed[name], lambda n: self.get(n, _seen + (name,)))
