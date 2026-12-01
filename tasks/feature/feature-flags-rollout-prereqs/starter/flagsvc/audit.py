"""Bounded log of the decisions handed out by the service."""

from __future__ import annotations

from collections import deque


class AuditLog:
    def __init__(self, capacity=100):
        self._entries = deque(maxlen=capacity)

    def record(self, decision):
        self._entries.append({"flag": decision.key, "value": decision.value, "reason": decision.reason})

    def recent(self, limit=10):
        """The last ``limit`` entries, oldest first (copies)."""
        if limit <= 0:
            return []
        return [dict(e) for e in list(self._entries)[-limit:]]
