"""Human readable output."""

from __future__ import annotations


def explain(decision):
    """``new-ui -> True (rule:beta)``"""
    return f"{decision.key} -> {decision.value!r} ({decision.reason})"
