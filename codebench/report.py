"""Static HTML report: an index of runs plus one page per run."""

from __future__ import annotations

import html
import json
from collections import defaultdict
from pathlib import Path

from .tasks import CATEGORIES, DIFFICULTIES, load_tasks, taskset_digest

STATUS_CLASS = {"pass": "ok", "fail": "bad", "error": "warn", "timeout": "warn", "no_code": "warn", "api_error": "muted"}

CSS = """
:root { --bg:#ffffff; --fg:#1d1f23; --muted:#6a6f78; --line:#e3e5e8; --card:#f6f7f9;
        --ok:#1f8a4c; --bad:#c23b3b; --warn:#b26a00; --accent:#2f5bd3; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#111317; --fg:#e6e8eb; --muted:#9aa0a8; --line:#2a2e35; --card:#191c21;
          --ok:#4cc27e; --bad:#ef6b6b; --warn:#e5a54a; --accent:#7ea2ff; }
}
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--fg);
       font:15px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
main { max-width: 1080px; margin: 0 auto; padding: 32px 16px 64px; }
h1 { font-size: 26px; margin: 0 0 4px; } h2 { font-size: 19px; margin: 36px 0 12px; }
p.sub { color: var(--muted); margin: 0 0 24px; }
a { color: var(--accent); text-decoration: none; } a:hover { text-decoration: underline; }
.table-wrap { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }
th, td { text-align: left; padding: 7px 10px; border-bottom: 1px solid var(--line); white-space: nowrap; }
th { color: var(--muted); font-weight: 600; font-size: 13px; }
td.num, th.num { text-align: right; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px; }
.card .k { color: var(--muted); font-size: 13px; } .card .v { font-size: 24px; font-weight: 650; }
.ok { color: var(--ok); } .bad { color: var(--bad); } .warn { color: var(--warn); } .muted { color: var(--muted); }
.bar { display:inline-block; height:8px; border-radius:4px; background:var(--ok); vertical-align:middle; margin-right:8px; }
details { border: 1px solid var(--line); border-radius: 8px; margin: 8px 0; background: var(--card); }
summary { cursor: pointer; padding: 8px 12px; }
details pre { margin: 0; padding: 12px; overflow-x: auto; font-size: 12.5px; line-height: 1.45;
              border-top: 1px solid var(--line); white-space: pre-wrap; word-break: break-word; }
.meta { color: var(--muted); font-size: 13px; }
"""


def _esc(x):
    return html.escape(str(x), quote=True)


def _page(title, body):
    return (f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>{_esc(title)}</title><style>{CSS}</style></head>"
            f"<body><main>{body}</main></body></html>")


def load_runs(results_dir: Path) -> list:
    runs = []
    for meta_path in sorted(Path(results_dir).glob("*/meta.json")):
        results_path = meta_path.parent / "results.jsonl"
        if not results_path.is_file():
            continue
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        records = {}
        for line in results_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                records[rec["task_id"]] = rec  # a re-run of a task replaces the earlier record
        runs.append({"meta": meta, "records": sorted(records.values(), key=lambda r: r["task_id"])})
    runs.sort(key=lambda r: r["meta"].get("started_utc", ""), reverse=True)
    return runs


def _rate(recs):
    if not recs:
        return None
    return sum(r["status"] == "pass" for r in recs) / len(recs)


def _fmt_rate(rate, n=None):
    if rate is None:
        return "<span class=\"muted\">–</span>"
    pct = f"{rate * 100:.0f}%"
    return pct if n is None else f"{pct} <span class=\"muted\">({round(rate * n)}/{n})</span>"


def _matrix(records):
    cells = defaultdict(list)
    for r in records:
        cells[(r["category"], r["difficulty"])].append(r)
        cells[(r["category"], "all")].append(r)
        cells[("all", r["difficulty"])].append(r)
        cells[("all", "all")].append(r)
    head = "".join(f"<th class=\"num\">{d}</th>" for d in DIFFICULTIES) + "<th class=\"num\">all</th>"
    rows = []
    for cat in CATEGORIES + ("all",):
        tds = "".join(
            f"<td class=\"num\">{_fmt_rate(_rate(cells[(cat, d)]), len(cells[(cat, d)]) or None)}</td>"
            for d in DIFFICULTIES + ("all",)
        )
        label = f"<b>{cat}</b>" if cat == "all" else cat
        rows.append(f"<tr><td>{label}</td>{tds}</tr>")
    return f"<div class=\"table-wrap\"><table><tr><th>pass rate</th>{head}</tr>{''.join(rows)}</table></div>"


def _run_page(run, task_titles):
    meta, records = run["meta"], run["records"]
    rate = _rate(records) or 0.0
    tokens = sum((r.get("completion_tokens") or 0) for r in records)
    statuses = defaultdict(int)
    for r in records:
        statuses[r["status"]] += 1
    cards = [
        ("pass@1", f"{rate * 100:.1f}%"),
        ("tasks", str(len(records))),
        ("output tokens", f"{tokens:,}"),
        ("not passed", ", ".join(f"{k} {v}" for k, v in sorted(statuses.items()) if k != "pass") or "none"),
    ]
    card_html = "".join(f"<div class=\"card\"><div class=\"k\">{k}</div><div class=\"v\">{_esc(v)}</div></div>" for k, v in cards)
    rows = []
    for r in records:
        cls = STATUS_CLASS.get(r["status"], "muted")
        tests = f"{r.get('tests_passed', 0)}/{r.get('tests_total', 0)}" if r.get("tests_total") else "–"
        rows.append(
            f"<tr><td><a href=\"#{_esc(r['task_id'])}\">{_esc(r['task_id'])}</a></td><td>{_esc(r['category'])}</td>"
            f"<td>{_esc(r['difficulty'])}</td><td class=\"{cls}\">{_esc(r['status'])}</td>"
            f"<td class=\"num\">{tests}</td><td class=\"num\">{r.get('latency_s') or '–'}</td>"
            f"<td class=\"num\">{r.get('completion_tokens') or '–'}</td></tr>"
        )
    details = []
    for r in records:
        cls = STATUS_CLASS.get(r["status"], "muted")
        title = task_titles.get(r["task_id"], "")
        body = []
        if r.get("error"):
            body.append(f"<pre>{_esc(r['error'])}</pre>")
        if r.get("ignored_files"):
            body.append(f"<pre>ignored files: {_esc(', '.join(r['ignored_files']))}</pre>")
        if r.get("response"):
            body.append(f"<pre>{_esc(r['response'])}</pre>")
        if r.get("test_log"):
            body.append(f"<pre>{_esc(r['test_log'])}</pre>")
        details.append(
            f"<details id=\"{_esc(r['task_id'])}\"><summary><span class=\"{cls}\">{_esc(r['status'])}</span> "
            f"{_esc(r['task_id'])} <span class=\"meta\">{_esc(title)}</span></summary>{''.join(body)}</details>"
        )
    sub = (f"model <b>{_esc(meta.get('model'))}</b> · provider {_esc(meta.get('provider'))} · "
           f"temperature {_esc(meta.get('temperature'))} · max tokens {_esc(meta.get('max_tokens', '–'))} · "
           f"sandbox {_esc(meta.get('sandbox'))} · "
           f"task set {_esc(meta.get('taskset_digest'))} · started {_esc(meta.get('started_utc'))}")
    body = (f"<p><a href=\"index.html\">← all runs</a></p><h1>{_esc(meta['run_id'])}</h1><p class=\"sub\">{sub}</p>"
            f"<div class=\"cards\">{card_html}</div><h2>By category and difficulty</h2>{_matrix(records)}"
            f"<h2>Tasks</h2><div class=\"table-wrap\"><table><tr><th>task</th><th>category</th><th>difficulty</th>"
            f"<th>status</th><th class=\"num\">tests</th><th class=\"num\">latency s</th><th class=\"num\">out tokens</th></tr>"
            f"{''.join(rows)}</table></div><h2>Model output and test logs</h2>{''.join(details)}")
    return _page(f"{meta['run_id']} · codebench-lite", body)


def build_site(results_dir: Path, out_dir: Path, tasks_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    tasks = load_tasks(tasks_dir)
    task_titles = {t.id: t.title for t in tasks}
    runs = load_runs(results_dir)
    for run in runs:
        (out_dir / f"run-{run['meta']['run_id']}.html").write_text(_run_page(run, task_titles), encoding="utf-8")

    # Only complete runs on the current task set are ranked; older runs stay listed under "All runs".
    current = taskset_digest(tasks)
    latest = {}
    for run in runs:
        if run["meta"].get("taskset_digest") == current and len(run["records"]) == len(tasks):
            latest.setdefault(run["meta"]["model"], run)
    board = []
    for model, run in sorted(latest.items(), key=lambda kv: -(_rate(kv[1]["records"]) or 0)):
        recs = run["records"]
        by_cat = "".join(f"<td class=\"num\">{_fmt_rate(_rate([r for r in recs if r['category'] == c]))}</td>" for c in CATEGORIES)
        expert = _fmt_rate(_rate([r for r in recs if r["difficulty"] == "expert"]))
        rate = _rate(recs) or 0.0
        tokens = sum((r.get("completion_tokens") or 0) for r in recs)
        cutoffs = sum(r.get("finish_reason") == "length" for r in recs)
        board.append(
            f"<tr><td><a href=\"run-{_esc(run['meta']['run_id'])}.html\">{_esc(model)}</a></td>"
            f"<td class=\"num\"><span class=\"bar\" style=\"width:{rate * 80:.0f}px\"></span>{rate * 100:.1f}%</td>{by_cat}"
            f"<td class=\"num\">{expert}</td><td class=\"num\">{tokens:,}</td><td class=\"num\">{cutoffs}</td>"
            f"<td class=\"num\">{_esc(run['meta'].get('max_tokens', '–'))}</td></tr>"
        )
    current_tag = " <span class=\"muted\">(current)</span>"
    all_runs = "".join(
        f"<tr><td><a href=\"run-{_esc(r['meta']['run_id'])}.html\">{_esc(r['meta']['run_id'])}</a></td>"
        f"<td>{_esc(r['meta'].get('model'))}</td><td class=\"num\">{_fmt_rate(_rate(r['records']), len(r['records']))}</td>"
        f"<td>{_esc(r['meta'].get('taskset_digest'))}{current_tag if r['meta'].get('taskset_digest') == current else ''}</td></tr>"
        for r in runs
    )
    counts = defaultdict(int)
    for t in tasks:
        counts[(t.category, t.difficulty)] += 1
    task_rows = "".join(
        f"<tr><td>{c}</td>" + "".join(f"<td class=\"num\">{counts[(c, d)]}</td>" for d in DIFFICULTIES)
        + f"<td class=\"num\">{sum(counts[(c, d)] for d in DIFFICULTIES)}</td></tr>"
        for c in CATEGORIES
    )
    cat_head = "".join(f"<th class=\"num\">{c}</th>" for c in CATEGORIES)
    diff_head = "".join(f"<th class=\"num\">{d}</th>" for d in DIFFICULTIES)
    body = (
        "<h1>codebench-lite</h1>"
        f"<p class=\"sub\">{len(tasks)} original Python coding tasks with hidden tests. Model answers run in a "
        "network-isolated sandbox; a task passes only when every hidden test passes.</p>"
        f"<h2>Leaderboard (latest full run per model on the current task set)</h2><div class=\"table-wrap\"><table><tr><th>model</th>"
        f"<th class=\"num\">pass@1</th>{cat_head}<th class=\"num\">expert</th><th class=\"num\">output tokens</th>"
        f"<th class=\"num\">hit token cap</th><th class=\"num\">max tokens</th></tr>"
        f"{''.join(board) or '<tr><td colspan=9 class=muted>no full run on the current task set yet</td></tr>'}</table></div>"
        "<p class=\"sub\">\"hit token cap\" counts tasks where the model used its whole output budget (mostly on reasoning) "
        "before finishing an answer; those count as failures.</p>"
        f"<h2>Task set</h2><div class=\"table-wrap\"><table><tr><th>category</th>{diff_head}<th class=\"num\">total</th></tr>{task_rows}</table></div>"
        f"<h2>All runs</h2><div class=\"table-wrap\"><table><tr><th>run</th><th>model</th><th class=\"num\">pass@1</th><th>task set</th></tr>{all_runs}</table></div>"
    )
    index = out_dir / "index.html"
    index.write_text(_page("codebench-lite", body), encoding="utf-8")
    return index
