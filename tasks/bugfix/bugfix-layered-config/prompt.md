Services using `Config` (`config.py`, which relies on `merge.py`) behave inconsistently:

- After `cfg.get("db.port")` has been called once, `cfg.set("db.port", 6543)` or `cfg.add_layer({...})` has no visible effect: later reads still return the old values.
- A key whose configured value is `None` (e.g. `{"proxy": None}`) is reported as missing, so `cfg.get("proxy", "direct")` returns `"direct"` instead of `None`.
- `deep_merge(defaults, overrides)` returns a dict that still shares nested dicts with its inputs: modifying `result["db"]["host"]` afterwards silently changes `defaults["db"]["host"]` too.

Fix the code so that it behaves as documented in the docstrings.
