Some problems with the tag helpers in `tags.py`:

- Records start to "inherit" tags from each other. After `a = make_record("a"); add_tags(a, ["urgent"]); b = make_record("b")`, record `b` already has the tag `urgent`.
- `make_record("x", [" Bug", "bug", "UI"])` gives tags `[" Bug", "bug", "UI", "ui"]` (the caller's tags are kept un-normalised and only the new ones are normalised) instead of `["bug", "ui"]`, and the list passed in by the caller gets modified as a side effect.
- `remove_tag(record, "  BUG ")` does not remove the tag `bug`.

Fix the module so it matches its docstrings.
