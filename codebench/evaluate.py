"""Assemble a work directory, run the hidden tests in a sandbox, parse the outcome."""

from __future__ import annotations

import re
import shutil
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

TEST_ARGV = ["python", "-I", "-B", "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-v"]
LOG_LIMIT = 6000

_RAN = re.compile(r"^Ran (\d+) tests? in [\d.]+s$", re.M)
_FAILED = re.compile(r"^FAILED \(([^)]*)\)$", re.M)


@dataclass
class TestOutcome:
    status: str  # pass | fail | error | timeout
    tests_total: int
    tests_passed: int
    duration_s: float
    log: str

    def to_dict(self):
        return asdict(self)


def build_workdir(task, overlay=None) -> Path:
    """Starter files, then the overlay (reference or model output), then hidden tests last."""
    workdir = Path(tempfile.mkdtemp(prefix=f"cb-{task.id}-"))
    files = dict(task.starter_files())
    files.update(overlay or {})
    files.update(task.test_files())
    files.setdefault("tests/__init__.py", "")
    for rel, text in files.items():
        dest = workdir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
    return workdir


def parse_unittest(stderr: str, returncode) -> tuple:
    """Return (status, total, passed) from unittest's summary lines.

    Uses the last summary so that anything the code under test printed earlier
    cannot override it.
    """
    runs = list(_RAN.finditer(stderr))
    if not runs:
        return "error", 0, 0
    last = runs[-1]
    total = int(last.group(1))
    tail = stderr[last.end():]
    failures = errors = 0
    failed = _FAILED.search(tail)
    if failed:
        for part in failed.group(1).split(","):
            key, _, value = part.strip().partition("=")
            if key in ("failures", "errors") and value.isdigit():
                if key == "failures":
                    failures = int(value)
                else:
                    errors = int(value)
    passed = max(total - failures - errors, 0)
    ok = re.search(r"^OK\b", tail, re.M) is not None
    if total == 0:
        return "error", 0, 0
    if returncode == 0 and ok and failures == 0 and errors == 0:
        return "pass", total, total
    return "fail", total, passed


def run_tests(task, overlay, sandbox, keep=False) -> TestOutcome:
    workdir = build_workdir(task, overlay)
    try:
        result = sandbox.run(workdir, TEST_ARGV, task.timeout_s)
    finally:
        if not keep:
            shutil.rmtree(workdir, ignore_errors=True)
    log = (result.stdout + result.stderr)[-LOG_LIMIT:]
    if result.timed_out:
        return TestOutcome("timeout", 0, 0, result.duration_s, log)
    status, total, passed = parse_unittest(result.stderr, result.returncode)
    return TestOutcome(status, total, passed, result.duration_s, log)
