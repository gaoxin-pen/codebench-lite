"""Site-wide configuration (``site.json``)."""

from __future__ import annotations

import json

from .errors import BuildError

CONFIG_PATH = "site.json"


def load_site(files):
    """``{"title": str, "base_url": str}``; ``base_url`` has no trailing slash."""
    site = {"title": "", "base_url": ""}
    text = files.get(CONFIG_PATH)
    if text is not None:
        try:
            doc = json.loads(text)
        except ValueError as exc:
            raise BuildError(f"{CONFIG_PATH}: invalid JSON: {exc}") from None
        if not isinstance(doc, dict):
            raise BuildError(f"{CONFIG_PATH}: expected an object")
        for key in ("title", "base_url"):
            if key in doc:
                if not isinstance(doc[key], str):
                    raise BuildError(f"{CONFIG_PATH}: {key} must be a string")
                site[key] = doc[key]
    site["base_url"] = site["base_url"].rstrip("/")
    return site
