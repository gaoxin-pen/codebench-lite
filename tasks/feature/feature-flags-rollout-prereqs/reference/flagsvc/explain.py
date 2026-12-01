"""Human readable output."""

from __future__ import annotations


def explain(decision):
    """``new-ui -> True (rule:beta)``, plus `` bucket=1234`` after rollout rules"""
    text = f"{decision.key} -> {decision.value!r} ({decision.reason})"
    if decision.bucket is not None:
        text += f" bucket={decision.bucket}"
    if decision.variant is not None:
        text += f" variant={decision.variant}"
    return text
