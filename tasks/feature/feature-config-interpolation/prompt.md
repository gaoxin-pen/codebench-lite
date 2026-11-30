The `config` package parses simple `key = value` text. Add variable interpolation.

Change the signature to `parse_config(text, env=None)`, where `env` is an optional mapping of strings to strings. Everything the parser does today must keep working.

Rules for values:

- `${name}` is replaced by the final value of key `name` from the same text. If the text has no such key, `env[name]` is used. Keys in the text win over `env`. Values taken from `env` are inserted as is, without further substitution.
- Substitution is recursive: a referenced value may itself contain references.
- When a key appears more than once, the last definition is the one that counts, both for the result and for references to it.
- `$$` produces a literal `$`. A `$` followed by anything other than `{` or `$` is kept as is, and so is a `$` at the end of a value.
- A name inside `${...}` must be non-empty and contain no whitespace or `}`.

Errors (all of them `ConfigError` or a subclass, with `.line` set to the 1-based line number given below):

- Reference to a name found neither in the text nor in `env`: `ConfigError`, line of the definition that contains the reference, and the message mentions the name.
- `${` without a closing `}`, or an invalid name: `ConfigError`, line of that definition.
- Circular references (including a key referring to itself): raise a new exception class `CycleError`, a subclass of `ConfigError`, defined in `config/errors.py` and importable as `from config import CycleError`. Its message contains the word `cycle`; `.line` is the line of any one definition taking part in the cycle.

Values that are never referenced are still checked, so every error above is raised even if nothing refers to the bad key.
