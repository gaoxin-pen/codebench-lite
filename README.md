# codebench-lite

[![ci](https://github.com/gaoxin-pen/codebench-lite/actions/workflows/ci.yml/badge.svg)](https://github.com/gaoxin-pen/codebench-lite/actions/workflows/ci.yml)

A small, reproducible benchmark for measuring how well LLMs solve everyday coding work:

- **algorithm**: implement a function from a precise spec
- **bugfix**: read a bug report and fix existing code without breaking what works
- **feature**: add a feature to a small multi-file codebase

Tasks come in four tiers: easy, medium, hard and expert. The expert tier is calibrated against a current reasoning model (see [Difficulty and calibration](#difficulty-and-calibration)).

Every task is original and comes with hidden unit tests. Model answers are executed in a network-isolated Docker sandbox, scored, stored as JSONL and published as a static report.

**Live report:** https://gaoxin-pen.github.io/codebench-lite/

## How a task is scored

```
task (prompt + starter files)
  -> model (temperature 0, one sample)
  -> extract the files it wrote (only files the task marks editable are accepted)
  -> work dir = starter files + model files + hidden tests (tests are copied last)
  -> Docker: no network, read-only root, 1 CPU, 512 MB, 256 pids, non-root, no capabilities, hard timeout
  -> python -m unittest
  -> pass only if every hidden test passes
```

## Quick start

Python 3.9+ and the standard library only. Docker is needed for the real sandbox.

```bash
python -m codebench list                              # show tasks
python -m codebench selfcheck --sandbox docker        # validate every task
export DEEPSEEK_API_KEY=...
python -m codebench run --provider deepseek --model deepseek-flash --sandbox docker
python -m codebench report                            # writes site/index.html
```

Any OpenAI-compatible endpoint works:

```bash
python -m codebench run --provider custom --base-url http://localhost:8000/v1 --key-env MY_KEY --model my-model
```

Useful flags: `--only <ids|category|difficulty>...` to run a subset, `--jobs N` for parallel requests, `--run-id` to name a run, `--max-tokens` (default 32768, because reasoning models count their thinking tokens against it).

## Task format

```
tasks/<category>/<id>/
  task.json     id, category, difficulty (easy|medium|hard|expert), title, editable files, timeout
  prompt.md     the spec or bug report shown to the model
  starter/      files shown to the model
  reference/    reference version of every editable file (never shown)
  tests/        hidden unittest files (never shown)
```

## Keeping the data clean

- `selfcheck` runs in CI on every push, inside the Docker sandbox: each reference must pass all of its tests, each starter must fail, and each task needs at least four tests.
- Static checks (unique ids, folder layout, editable files covered by the reference) run as unit tests.
- Every run records a hash of the full task set, so scores from different task versions are never mixed silently.
- Results are append-only JSONL with the raw model response, the files it wrote, files it tried to write but was not allowed to, token counts, latency and the test log.

## Difficulty and calibration

The first 50 tasks (easy, medium, hard) turned out to be too easy for current reasoning models: `deepseek-flash` solved 49 or 50 of them depending on the run. The `expert` tier (12 tasks) was added so that scores separate models again:

- **algorithm**: a linear-time regex matcher, a cron next-fire calculator with time zones and DST, exact weighted quota allocation with nested groups, and a job scheduler with workers, locks, memory and release times. Most include large inputs where a naive solution times out.
- **bugfix**: codebases of 6 to 10 files (subscription billing, a template engine, a job queue with leases, log analytics) with 7 to 12 related bugs behind symptom-style reports. The root causes sit in different modules from the symptoms.
- **feature**: codebases of 7 to 10 files where the feature crosses several layers: NULL semantics and LEFT JOIN in a mini SQL engine, task dependencies with undo and file-format migration, feature-flag rollouts and prerequisites, and incremental static-site builds.

Every expert task was run against `deepseek-flash` while it was being written. Each failure was read and classified as a model error or a task problem, and task problems were fixed. Two observations:

- The model almost never returns wrong code on these tasks. When it fails, it has spent its whole output budget on reasoning and never written an answer (`finish_reason = length`, status `no_code`). The leaderboard therefore shows output tokens and token-cap hits next to the pass rate.
- Scores depend on the output budget. With `--max-tokens 65536`, two tasks that failed at 32768 were solved, using about 44k and 49k output tokens; `algo-regex-nfa` still was not. Published scores use 32768, and the value is recorded in each run's `meta.json`.

## Running in CI

- `ci.yml`: harness tests and task self-check on every push.
- `bench.yml`: manual run against a model (`Actions -> bench -> Run workflow`); results are committed to `results/`.
- `pages.yml`: rebuilds and publishes the report after each push or benchmark run.

## Limitations

- pass@1 at temperature 0 with a single sample; no confidence intervals yet. Temperature 0 is not fully deterministic, so a task near the token cap can flip between runs.
- Expert tasks were calibrated on one model. A task that is hard for one model may be easy for another.
- The scorer reads unittest's summary from inside the sandbox. It is not hardened against a model that deliberately forges test output.
- The `macos` sandbox (sandbox-exec) is for local development only; it has no memory limit.

## License

MIT
