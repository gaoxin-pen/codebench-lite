import calendar
from datetime import date, datetime, timedelta

_RANGES = [(0, 59), (0, 23), (1, 31), (1, 12), (0, 6)]
_MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
_DOWS = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]


def _num(tok, fi):
    if tok and all("0" <= c <= "9" for c in tok):
        return int(tok)
    up = tok.upper()
    if fi == 3 and up in _MONTHS:
        return _MONTHS.index(up) + 1
    if fi == 4 and up in _DOWS:
        return _DOWS.index(up)
    raise ValueError("bad value %r" % tok)


def _checked(tok, fi):
    v = _num(tok, fi)
    lo, hi = _RANGES[fi]
    if v < lo or v > hi:
        raise ValueError("out of range")
    return v


class _Field:
    def __init__(self):
        self.values = set()
        self.last = False          # dom L
        self.nth = set()           # (dow, n)
        self.lastdow = set()       # dow


def _parse_field(text, fi):
    lo, hi = _RANGES[fi]
    f = _Field()
    for item in text.split(","):
        if not item:
            raise ValueError("empty item")
        if item == "L" and fi == 2:
            f.last = True
            continue
        if fi == 4 and "#" in item:
            d, _, n = item.partition("#")
            if len(n) != 1 or n not in "12345" or "/" in item or "-" in d:
                raise ValueError("bad #")
            f.nth.add((_checked(d, fi), int(n)))
            continue
        if fi == 4 and item[-1] == "L" and "/" not in item and "-" not in item and item.upper() != "L":
            # numeric or name followed by L; note names never end with L here ("SUN".."SAT" don't)
            f.lastdow.add(_checked(item[:-1], fi))
            continue
        step = 1
        body = item
        if "/" in item:
            body, s = item.split("/", 1)
            if not s or not all("0" <= c <= "9" for c in s):
                raise ValueError("step")
            step = int(s)
            if step < 1:
                raise ValueError("step")
            if body != "*" and "-" not in body:
                raise ValueError("a/s")
        if body == "*":
            seq = list(range(lo, hi + 1))
        elif "-" in body:
            x, y = body.split("-", 1)
            a, b = _checked(x, fi), _checked(y, fi)
            if a <= b:
                seq = list(range(a, b + 1))
            else:
                seq = list(range(a, hi + 1)) + list(range(lo, b + 1))
        else:
            seq = [_checked(body, fi)]
        f.values.update(seq[::step])
    return f


def _parse(expr):
    parts = expr.split()
    if len(parts) != 5:
        raise ValueError("need 5 fields")
    fields = [_parse_field(p, i) for i, p in enumerate(parts)]
    return fields, parts[2].startswith("*"), parts[4].startswith("*")


def _dom_ok(f, day):
    if day.day in f.values:
        return True
    return f.last and day.day == calendar.monthrange(day.year, day.month)[1]


def _dow_ok(f, day):
    w = (day.weekday() + 1) % 7
    if w in f.values:
        return True
    if (w, (day.day - 1) // 7 + 1) in f.nth:
        return True
    return w in f.lastdow and day.day + 7 > calendar.monthrange(day.year, day.month)[1]


def _sunday(year, month, n):
    d = date(year, month, 1)
    first = d + timedelta(days=(6 - d.weekday()) % 7)
    return first + timedelta(days=7 * (n - 1))


class _Zone:
    def __init__(self, std, dst):
        self.std = std
        self.dst = dst
        self._cache = {}

    def transitions(self, year):
        t = self._cache.get(year)
        if t is None:
            sd, ed = _sunday(year, 3, 2), _sunday(year, 11, 1)
            start = datetime(year, 3, sd.day, 2, 0) - timedelta(minutes=self.std)
            end = datetime(year, 11, ed.day, 2, 0) - timedelta(minutes=self.std + 60)
            t = (sd, ed, start, end)
            self._cache[year] = t
        return t

    def offset_at(self, u):
        if not self.dst:
            return self.std
        y = (u + timedelta(minutes=self.std)).year
        _, _, start, end = self.transitions(y)
        return self.std + 60 if start <= u < end else self.std

    def utc_candidates(self, local):
        offs = [self.std, self.std + 60] if self.dst else [self.std]
        out = []
        for off in offs:
            try:
                u = local - timedelta(minutes=off)
            except OverflowError:
                continue
            if self.offset_at(u) == off:
                out.append(u)
        return out

    def is_transition_day(self, day):
        if not self.dst:
            return False
        sd, ed, _, _ = self.transitions(day.year)
        return day == sd or day == ed


def next_fire(expr, after, utc_offset_minutes=0, dst=False):
    (mi, ho, dom, mo, dow), dom_star, dow_star = _parse(expr)
    zone = _Zone(utc_offset_minutes, dst)
    mins_sorted = sorted(mi.values)
    hours_sorted = sorted(ho.values)
    try:
        local_after = after + timedelta(minutes=zone.offset_at(after))
    except OverflowError:
        return None
    day = local_after.date()
    last_year = min(local_after.year + 8, 9999)
    end = date(last_year, 12, 31)
    while day <= end:
        if day.month not in mo.values:
            if day.month == 12:
                if day.year >= 9999:
                    return None
                day = date(day.year + 1, 1, 1)
            else:
                day = date(day.year, day.month + 1, 1)
            continue
        a = _dom_ok(dom, day)
        b = _dow_ok(dow, day)
        ok = (a and b) if (dom_star or dow_star) else (a or b)
        if ok:
            trans = zone.is_transition_day(day)
            best = None
            for h in hours_sorted:
                for m in mins_sorted:
                    local = datetime(day.year, day.month, day.day, h, m)
                    for u in zone.utc_candidates(local):
                        if u > after and (best is None or u < best):
                            best = u
                    if best is not None and not trans:
                        break
                if best is not None and not trans:
                    break
            if best is not None:
                return best
        if day == date.max:
            return None
        day += timedelta(days=1)
    return None
