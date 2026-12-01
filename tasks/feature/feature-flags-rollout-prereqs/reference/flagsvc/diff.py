"""Comparing two parsed configurations."""

from __future__ import annotations


def config_diff(old, new):
    """{"added": [...], "removed": [...], "changed": [...], "affected": [...]}, all sorted flag keys.

    A flag is *changed* when its parsed definition differs in any way.  Segment
    changes are not reported as changes of their own.

    *affected* lists the flags of the new configuration whose evaluation may differ
    from before: added and changed flags, flags with a rule condition that refers to
    a segment whose definition was added, removed or changed, and, repeatedly, every
    flag that lists an affected flag in ``requires``.
    """
    added = sorted(set(new.flags) - set(old.flags))
    removed = sorted(set(old.flags) - set(new.flags))
    changed = sorted(k for k in set(old.flags) & set(new.flags) if old.flags[k] != new.flags[k])
    moved = {n for n in set(old.segments) | set(new.segments) if old.segments.get(n) != new.segments.get(n)}
    affected = set(added) | set(changed)
    for key, flag in new.flags.items():
        if any(c.segment in moved for rule in flag.rules for c in rule.when if c.segment is not None):
            affected.add(key)
    grew = True
    while grew:
        grew = False
        for key, flag in new.flags.items():
            if key not in affected and any(r.flag in affected for r in flag.requires):
                affected.add(key)
                grew = True
    return {"added": added, "removed": removed, "changed": changed, "affected": sorted(affected)}
