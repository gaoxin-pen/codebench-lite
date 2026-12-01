"""Flag evaluation.

Order of checks for one flag: disabled -> schedule -> prerequisites in order ->
rules in order -> default value.  Prerequisite flags are evaluated recursively with the
same context and the same rules (they may have prerequisites and rollouts too).

Rollout: bucket = int(sha256(f"{salt}:{value}").hexdigest()[:8], 16) % 10000
where ``value`` is ``str(ctx.get(rollout.by))``; the context is in the rollout when
bucket < round(percent * 100).  A missing attribute is never in the rollout.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Optional

from .conditions import matches


@dataclass(frozen=True)
class Decision:
    key: str
    value: Any
    reason: str  # "off", "rule:<id>" or "default"
    rule_id: Optional[str] = None
    bucket: Optional[int] = None
    variant: Optional[int] = None


def bucket_of(salt, value):
    digest = hashlib.sha256(f"{salt}:{value}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 10000


def evaluate_flag(config, key, ctx, now=None):
    flag = config.flags[key]
    if not flag.enabled:
        return Decision(key, flag.off_value, "off")
    sched = flag.schedule
    if sched is not None and now is not None:
        if (sched.start is not None and now < sched.start) or (sched.end is not None and now >= sched.end):
            return Decision(key, flag.off_value, "schedule")
    for req in flag.requires:
        if evaluate_flag(config, req.flag, ctx, now).value != req.value:
            return Decision(key, flag.off_value, f"prerequisite:{req.flag}")
    for rule in flag.rules:
        if all(matches(cond, ctx, config) for cond in rule.when):
            bucket = None
            if rule.rollout is not None:
                actual = ctx.get(rule.rollout.by)
                if actual is None:
                    continue
                bucket = bucket_of(flag.salt, actual)
                if bucket >= round(rule.rollout.percent * 100):
                    continue
            if rule.split is not None:
                actual = ctx.get(rule.split.by)
                if actual is None:
                    continue
                point = bucket_of(f"{flag.salt}:{rule.id}", actual)
                upper = 0
                for index, variant in enumerate(rule.split.variants):
                    upper += round(variant.weight * 100)
                    if point < upper:
                        return Decision(key, variant.value, f"rule:{rule.id}", rule.id, bucket, index)
            return Decision(key, rule.serve, f"rule:{rule.id}", rule.id, bucket)
    return Decision(key, flag.default_value, "default")
