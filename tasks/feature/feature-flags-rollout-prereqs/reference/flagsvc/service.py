"""FlagService: the public entry point."""

from __future__ import annotations

import json

from .audit import AuditLog
from .config import parse_config
from .diff import config_diff
from .errors import ConfigError, UnknownFlag
from .evaluator import evaluate_flag
from .explain import explain as render


class FlagService:
    def __init__(self, document):
        self._config = parse_config(document)
        self._stats = {}
        self._audit = AuditLog()

    @classmethod
    def from_json(cls, text):
        try:
            document = json.loads(text)
        except ValueError as exc:
            raise ConfigError(f"invalid JSON: {exc}") from None
        return cls(document)

    def reload(self, document):
        """Replace the configuration atomically: on ConfigError nothing changes.
        Statistics and the audit log are kept.  Returns ``config_diff(old, new)``."""
        new = parse_config(document)
        diff = config_diff(self._config, new)
        self._config = new
        return diff

    def keys(self):
        return sorted(self._config.flags)

    def _decide(self, key, ctx, now=None):
        if key not in self._config.flags:
            raise UnknownFlag(key)
        decision = evaluate_flag(self._config, key, ctx, now)
        self._audit.record(decision)
        counts = self._stats.setdefault(key, {})
        counts[decision.reason] = counts.get(decision.reason, 0) + 1
        return decision

    def evaluate(self, key, ctx, now=None):
        """Return the Decision and count it in the statistics."""
        return self._decide(key, ctx, now)

    def value(self, key, ctx, default=None, now=None):
        """The served value, or ``default`` if the flag does not exist."""
        if key not in self._config.flags:
            return default
        return self._decide(key, ctx, now).value

    def evaluate_all(self, ctx, now=None):
        """{key: Decision} for every flag, keys in sorted order; each flag counted once."""
        return {key: self._decide(key, ctx, now) for key in self.keys()}

    def explain(self, key, ctx, now=None):
        return render(self._decide(key, ctx, now))

    def recent(self, limit=10):
        """The last decisions handed out, oldest first, as {flag, value, reason} dicts."""
        return self._audit.recent(limit)

    def stats(self):
        """{flag key: {reason: count}} (a copy)."""
        return {key: dict(counts) for key, counts in self._stats.items()}

    def reset_stats(self):
        self._stats.clear()
