The `cli` package contains a small argument parser. Add single-letter short names. Existing long-form behaviour must keep working.

- `add_flag(name, short=None)` and `add_option(name, default=None, short=None)` take an optional `short`: a string of exactly one character, a letter. Anything else raises `ValueError`, and so does a `short` already used by another flag or option. Both methods still return `self`.
- In `parse`, an argument that starts with a single `-` followed by at least one more character is a cluster of short names, read left to right:
  - a short flag sets that flag to `True` and reading continues with the next character;
  - a short option consumes the rest of the cluster as its value if any characters remain (`-ofile` gives `"file"`), otherwise the next argument (`-o file`), exactly like `--out file` does today. After an option the cluster is finished. If no value is available, raise `UsageError`.
  - so `-vqo out.txt` sets `v`, `q` and gives `o` the value `"out.txt"`.
  - a character that is not a registered short name raises `UsageError`.
- A lone `-` and everything after a `--` argument are still positional, as before. Values and negative-looking positionals after `--` are not interpreted.
- Long names (`--verbose`, `--out x`, `--out=x`) work as before.
- The result dict is unchanged: it is keyed by the long names, plus `"args"` for positionals.
