"""Flag evaluation.

Order of checks for one flag: disabled -> rules in order -> default value.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from .conditions import matches


@dataclass(frozen=True)
class Decision:
    key: str
    value: Any
    reason: str  # "off", "rule:<id>" or "default"
    rule_id: Optional[str] = None


def evaluate_flag(config, key, ctx):
    flag = config.flags[key]
    if not flag.enabled:
        return Decision(key, flag.off_value, "off")
    for rule in flag.rules:
        if all(matches(cond, ctx, config) for cond in rule.when):
            return Decision(key, rule.serve, f"rule:{rule.id}", rule.id)
    return Decision(key, flag.default_value, "default")
