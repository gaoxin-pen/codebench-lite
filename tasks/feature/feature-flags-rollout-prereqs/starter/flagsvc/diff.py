"""Comparing two parsed configurations."""

from __future__ import annotations


def config_diff(old, new):
    """{"added": [...], "removed": [...], "changed": [...]} with sorted flag keys.

    A flag is *changed* when its parsed definition differs in any way.
    Segment changes are not reported on their own.
    """
    added = sorted(set(new.flags) - set(old.flags))
    removed = sorted(set(old.flags) - set(new.flags))
    changed = sorted(k for k in set(old.flags) & set(new.flags) if old.flags[k] != new.flags[k])
    return {"added": added, "removed": removed, "changed": changed}
