"""Sandboxes that execute untrusted, model-written code.

``docker``  the real sandbox: no network, read-only root, CPU/memory/pid limits,
            unprivileged user. Used in CI.
``macos``   a lighter sandbox for local development on macOS, built on
            sandbox-exec: no network, writes only inside the work directory,
            home directory unreadable, scrubbed environment, wall-clock timeout.
            It has no memory limit, so do not use it for untrusted bulk runs.
"""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from pathlib import Path


@dataclass
class RunResult:
    returncode: object  # int or None when killed
    stdout: str
    stderr: str
    timed_out: bool
    duration_s: float


def _communicate(proc, timeout_s, on_timeout):
    start = time.monotonic()
    try:
        out, err = proc.communicate(timeout=timeout_s)
        timed_out = False
    except subprocess.TimeoutExpired:
        on_timeout()
        out, err = proc.communicate()
        timed_out = True
    return RunResult(
        returncode=None if timed_out else proc.returncode,
        stdout=out.decode("utf-8", "replace"),
        stderr=err.decode("utf-8", "replace"),
        timed_out=timed_out,
        duration_s=round(time.monotonic() - start, 3),
    )


class DockerSandbox:
    name = "docker"

    def __init__(self, image: str = "python:3.11-slim", memory: str = "512m", cpus: str = "1"):
        if not shutil.which("docker"):
            raise RuntimeError("docker not found")
        self.image, self.memory, self.cpus = image, memory, cpus

    def run(self, workdir: Path, argv: list, timeout_s: int) -> RunResult:
        os.chmod(workdir, 0o777)
        for p in Path(workdir).rglob("*"):
            os.chmod(p, 0o777 if p.is_dir() else 0o666)
        cname = f"codebench-{uuid.uuid4().hex[:12]}"
        cmd = [
            "docker", "run", "--rm", "--name", cname,
            "--network", "none",
            "--cpus", self.cpus, "--memory", self.memory, "--memory-swap", self.memory,
            "--pids-limit", "256",
            "--read-only", "--tmpfs", "/tmp:rw,size=64m",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--user", "65534:65534", "-e", "HOME=/tmp",
            "-v", f"{Path(workdir).resolve()}:/work", "-w", "/work",
            self.image, "timeout", "-s", "KILL", str(timeout_s), *argv,
        ]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        def kill():
            subprocess.run(["docker", "kill", cname], capture_output=True)
            proc.kill()

        result = _communicate(proc, timeout_s + 60, kill)
        if result.returncode == 137:  # killed by `timeout -s KILL`
            result.timed_out = True
            result.returncode = None
        return result


_MAC_PROFILE = """(version 1)
(allow default)
(deny network*)
(deny file-write*)
(allow file-write* (subpath "{workdir}") (literal "/dev/null") (literal "/dev/zero") (literal "/dev/tty") (regex #"^/dev/fd/"))
(deny file-read* (subpath "{home}"))
"""


class MacSandbox:
    name = "macos"

    def __init__(self, python: str = None):
        if sys.platform != "darwin" or not shutil.which("sandbox-exec"):
            raise RuntimeError("sandbox-exec is only available on macOS")
        self.python = python or sys.executable

    def run(self, workdir: Path, argv: list, timeout_s: int) -> RunResult:
        workdir = Path(os.path.realpath(workdir))
        profile = _MAC_PROFILE.format(workdir=workdir, home=os.path.realpath(Path.home()))
        argv = [self.python if a == "python" else a for a in argv]
        env = {"PATH": "/usr/bin:/bin", "HOME": str(workdir), "LANG": "en_US.UTF-8", "TMPDIR": str(workdir)}
        proc = subprocess.Popen(
            ["sandbox-exec", "-p", profile, *argv],
            cwd=workdir, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True,
        )

        def kill():
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

        return _communicate(proc, timeout_s, kill)


def make_sandbox(name: str = "auto"):
    if name == "auto":
        name = "macos" if sys.platform == "darwin" and shutil.which("sandbox-exec") else "docker"
    if name == "docker":
        return DockerSandbox()
    if name == "macos":
        return MacSandbox()
    raise ValueError(f"unknown sandbox {name!r}")
