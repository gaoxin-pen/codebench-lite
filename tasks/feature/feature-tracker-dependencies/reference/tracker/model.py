"""The Task record and input normalisation helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from .errors import ValidationError

STATUSES = ("open", "done")
MIN_PRIORITY, MAX_PRIORITY = 1, 5  # 1 is the most urgent


def normalize_title(title):
    if not isinstance(title, str) or not title.strip():
        raise ValidationError("title must not be empty")
    return " ".join(title.split())


def normalize_priority(priority):
    if isinstance(priority, bool) or not isinstance(priority, int) or not MIN_PRIORITY <= priority <= MAX_PRIORITY:
        raise ValidationError(f"priority must be an integer from {MIN_PRIORITY} to {MAX_PRIORITY}")
    return priority


def normalize_tags(tags):
    """Every tag list that enters the system goes through here: lower-cased,
    stripped, de-duplicated and sorted."""
    out = set()
    for tag in tags:
        tag = str(tag).strip().lower()
        if not tag:
            raise ValidationError("tags must not be empty")
        out.add(tag)
    return sorted(out)


@dataclass
class Task:
    id: int
    title: str
    priority: int = 3
    tags: List[str] = field(default_factory=list)
    status: str = "open"
    notes: str = ""
    blocked_by: List[int] = field(default_factory=list)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "priority": self.priority,
            "tags": list(self.tags),
            "status": self.status,
            "notes": self.notes,
            "blocked_by": sorted(self.blocked_by),
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            id=data["id"],
            title=data["title"],
            priority=data["priority"],
            tags=list(data["tags"]),
            status=data["status"],
            notes=data.get("notes", ""),
            blocked_by=sorted(data.get("blocked_by", [])),
        )
