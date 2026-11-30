from .errors import CycleError, FormulaError
from .formula import evaluate, parse, refs


class Sheet:
    """Cells hold a literal integer ("42") or a formula ("=A1+2")."""

    def __init__(self):
        self._raw = {}
        self._parsed = {}
        self._deps = {}    # cell -> cells its formula references
        self._rdeps = {}   # cell -> cells whose formulas reference it
        self._cache = {}
        self.evaluations = 0

    def _reaches(self, starts, target):
        seen = set()
        stack = list(starts)
        while stack:
            n = stack.pop()
            if n == target:
                return True
            if n in seen:
                continue
            seen.add(n)
            stack.extend(self._deps.get(n, ()))
        return False

    def _invalidate(self, name):
        stack = [name]
        seen = set()
        while stack:
            n = stack.pop()
            if n in seen:
                continue
            seen.add(n)
            self._cache.pop(n, None)
            stack.extend(self._rdeps.get(n, ()))

    def set(self, name, raw):
        raw = str(raw)
        if raw == self._raw.get(name, ""):
            return
        parsed = None
        deps = set()
        if raw.startswith("="):
            parsed = parse(raw[1:])
            deps = refs(parsed)
        elif raw != "":
            try:
                int(raw)
            except ValueError:
                raise FormulaError("not an integer: %r" % raw) from None
        if self._reaches(deps, name):
            raise CycleError(name)
        for d in self._deps.get(name, ()):
            self._rdeps[d].discard(name)
        self._deps[name] = deps
        for d in deps:
            self._rdeps.setdefault(d, set()).add(name)
        self._invalidate(name)
        if raw == "":
            self._raw.pop(name, None)
        else:
            self._raw[name] = raw
        if parsed is None:
            self._parsed.pop(name, None)
        else:
            self._parsed[name] = parsed

    def raw(self, name):
        return self._raw.get(name, "")

    def get(self, name):
        raw = self._raw.get(name)
        if raw is None:
            return 0
        if name not in self._parsed:
            return int(raw)
        if name in self._cache:
            return self._cache[name]
        value = evaluate(self._parsed[name], self.get)
        self.evaluations += 1
        self._cache[name] = value
        return value
