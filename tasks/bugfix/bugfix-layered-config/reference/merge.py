"""Dictionary merging helpers."""

import copy


def deep_merge(base, override):
    """Return a new dict that is `base` updated with `override`, recursively.

    * Where both sides hold a dict for the same key, those dicts are merged
      recursively; for any other combination the value from `override` wins.
    * Neither input is modified, and the result shares no nested dicts or
      lists with either input: changing the result later must never change
      `base` or `override`.
    """
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result
