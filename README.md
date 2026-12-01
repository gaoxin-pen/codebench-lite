# codebench-lite

[![ci](https://github.com/gaoxin-pen/codebench-lite/actions/workflows/ci.yml/badge.svg)](https://github.com/gaoxin-pen/codebench-lite/actions/workflows/ci.yml)

A small, reproducible benchmark for measuring how well LLMs solve everyday coding work:

- **algorithm**: implement a function from a precise spec
- **bugfix**: read a bug report and fix existing code without breaking what works
- **feature**: add a feature to a small multi-file codebase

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
  task.json     id, category, difficulty, title, editable files, timeout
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

## Running in CI

- `ci.yml`: harness tests and task self-check on every push.
- `bench.yml`: manual run against a model (`Actions -> bench -> Run workflow`); results are committed to `results/`.
- `pages.yml`: rebuilds and publishes the report after each push or benchmark run.

## Limitations

- pass@1 at temperature 0 with a single sample; no confidence intervals yet.
- The scorer reads unittest's summary from inside the sandbox. It is not hardened against a model that deliberately forges test output.
- The `macos` sandbox (sandbox-exec) is for local development only; it has no memory limit.

## License

MIT
