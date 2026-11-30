Implement `sort_versions(versions)` in `versions.py`. It takes a list of version strings and returns a new list sorted from lowest to highest precedence.

Version format:

- `MAJOR[.MINOR[.PATCH]]`, each a non-negative decimal integer without a sign. Missing MINOR or PATCH count as 0, so `1.2` and `1.2.0` have equal precedence.
- Optionally followed by `-` and a pre-release made of one or more dot-separated identifiers. Each identifier is non-empty and uses only `[0-9A-Za-z-]`.
- Leading and trailing whitespace is ignored. The returned list keeps each input string exactly as given, including its whitespace.

Precedence rules:

1. Compare MAJOR, MINOR, PATCH numerically.
2. If those are equal, a version with a pre-release is lower than one without.
3. Two pre-releases are compared identifier by identifier from the left. Identifiers made only of digits compare numerically; others compare by ASCII order; a numeric identifier is always lower than a non-numeric one. If all compared identifiers are equal, the pre-release with fewer identifiers is lower.
4. Versions with equal precedence keep their original relative order.

Raise `ValueError` if any string is not a valid version (for example `""`, `"1..2"`, `"1.2.3.4"`, `"v1.0"`, `"1.0-"`, `"1.0-alpha..1"`, `"-1.0"`). The input list must not be modified.
