Config loading with `parse_ini` (in `iniparse.py`) breaks on real-world files:

- `url = http://example.com/?a=1&b=2` crashes with `ValueError: too many values to unpack` (a value containing `=`).
- `home = http://example.com/#top` loses everything after the `#`, although the `#` is not an inline comment (only `;`/`#` preceded by whitespace are).
- When a section header is repeated later in the file, the keys from its first occurrence disappear.

Fix the parser so it behaves as documented.
