"""Command line entry point: list, selfcheck, run, report."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from . import __version__
from .evaluate import run_tests
from .llm import ChatClient, load_env_file
from .prompting import build_messages, extract_files
from .sandbox import make_sandbox
from .tasks import load_tasks, taskset_digest, validate_task

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENV_FILE = "~/.config/codebench/deepseek.env"


def cmd_list(args):
    tasks = load_tasks(args.tasks, args.only)
    for t in tasks:
        print(f"{t.id:40s} {t.category:10s} {t.difficulty:7s} {t.title}")
    print(f"{len(tasks)} tasks, digest {taskset_digest(tasks)}")


def cmd_selfcheck(args):
    """Every task must pass with its reference solution and fail with the starter code."""
    tasks = load_tasks(args.tasks, args.only)
    sandbox = make_sandbox(args.sandbox)
    bad = 0
    for t in tasks:
        problems = validate_task(t)
        if not problems:
            ref = run_tests(t, t.reference_files(), sandbox)
            if ref.status != "pass":
                problems.append(f"reference does not pass: {ref.status} {ref.tests_passed}/{ref.tests_total}\n{ref.log[-1500:]}")
            elif ref.tests_total < args.min_tests:
                problems.append(f"only {ref.tests_total} tests (min {args.min_tests})")
            base = run_tests(t, {}, sandbox)
            if base.status == "pass":
                problems.append("starter code already passes the tests")
        mark = "ok  " if not problems else "FAIL"
        print(f"{mark} {t.id}")
        for p in problems:
            print("     " + p.replace("\n", "\n     "))
        bad += bool(problems)
    print(f"{len(tasks) - bad}/{len(tasks)} tasks ok (sandbox: {sandbox.name})")
    return 1 if bad else 0


def _slug(text):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("-")


def cmd_run(args):
    load_env_file(args.env_file)
    tasks = load_tasks(args.tasks, args.only)
    if not tasks:
        print("no tasks selected", file=sys.stderr)
        return 2
    sandbox = make_sandbox(args.sandbox)
    client = ChatClient.from_provider(
        args.provider, args.model, base_url=args.base_url, key_env=args.key_env,
        temperature=args.temperature, max_tokens=args.max_tokens,
    )
    run_id = args.run_id or f"{dt.datetime.utcnow():%Y%m%d-%H%M%S}-{_slug(args.model)}"
    out_dir = Path(args.out) / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {
        "run_id": run_id,
        "model": args.model,
        "provider": args.provider,
        "temperature": args.temperature,
        "max_tokens": args.max_tokens,
        "sandbox": sandbox.name,
        "harness_version": __version__,
        "taskset_digest": taskset_digest(tasks),
        "task_count": len(tasks),
        "started_utc": dt.datetime.utcnow().isoformat(timespec="seconds") + "Z",
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    results_path = out_dir / "results.jsonl"
    lock = threading.Lock()

    def solve(task):
        record = {"task_id": task.id, "category": task.category, "difficulty": task.difficulty, "model": args.model}
        try:
            reply = client.complete(build_messages(task))
        except Exception as exc:  # API failure is recorded, not fatal
            record.update(status="api_error", tests_total=0, tests_passed=0, error=str(exc)[:500])
            return record
        files, ignored = extract_files(reply["text"], task.editable)
        record.update({k: reply[k] for k in ("finish_reason", "prompt_tokens", "completion_tokens", "latency_s", "model_reported")})
        record.update(files_written=sorted(files), ignored_files=ignored, response=reply["text"])
        if not files:
            record.update(status="no_code", tests_total=0, tests_passed=0, test_log="")
            return record
        outcome = run_tests(task, files, sandbox)
        record.update(status=outcome.status, tests_total=outcome.tests_total, tests_passed=outcome.tests_passed,
                      test_duration_s=outcome.duration_s, test_log=outcome.log)
        return record

    done = 0
    with ThreadPoolExecutor(max_workers=args.jobs) as pool, results_path.open("a", encoding="utf-8") as fh:
        futures = {pool.submit(solve, t): t for t in tasks}
        for fut in as_completed(futures):
            record = fut.result()
            with lock:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                fh.flush()
                done += 1
                print(f"[{done}/{len(tasks)}] {record['status']:9s} {record['task_id']}", flush=True)
    meta["finished_utc"] = dt.datetime.utcnow().isoformat(timespec="seconds") + "Z"
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    records = [json.loads(l) for l in results_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    passed = sum(r["status"] == "pass" for r in records)
    print(f"{run_id}: {passed}/{len(records)} passed -> {results_path}")
    return 0


def cmd_report(args):
    from .report import build_site

    index = build_site(Path(args.results), Path(args.out), Path(args.tasks))
    print(f"report written to {index}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="codebench", description=__doc__)
    parser.add_argument("--tasks", default=str(ROOT / "tasks"), help="tasks directory")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("list", help="list tasks")
    p.add_argument("--only", nargs="*", help="task ids, categories or difficulties")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("selfcheck", help="validate every task against its reference")
    p.add_argument("--only", nargs="*")
    p.add_argument("--sandbox", default="auto", choices=["auto", "docker", "macos"])
    p.add_argument("--min-tests", type=int, default=4)
    p.set_defaults(func=cmd_selfcheck)

    p = sub.add_parser("run", help="run a model on the tasks")
    p.add_argument("--provider", default="deepseek")
    p.add_argument("--model", required=True)
    p.add_argument("--base-url")
    p.add_argument("--key-env")
    p.add_argument("--env-file", default=DEFAULT_ENV_FILE)
    p.add_argument("--temperature", type=float, default=0.0)
    p.add_argument("--max-tokens", type=int, default=32768)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--only", nargs="*")
    p.add_argument("--sandbox", default="auto", choices=["auto", "docker", "macos"])
    p.add_argument("--out", default=str(ROOT / "results"))
    p.add_argument("--run-id")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("report", help="build the static HTML report")
    p.add_argument("--results", default=str(ROOT / "results"))
    p.add_argument("--out", default=str(ROOT / "site"))
    p.set_defaults(func=cmd_report)

    args = parser.parse_args(argv)
    return args.func(args) or 0
