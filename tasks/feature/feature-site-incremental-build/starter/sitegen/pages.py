"""Content pages: discovery, metadata and URLs."""

from __future__ import annotations

import posixpath
from dataclasses import dataclass, field
from typing import Optional

from . import frontmatter
from .errors import BuildError

CONTENT_DIR = "content/"
RESERVED = ("title", "date", "tags", "draft", "layout")


@dataclass
class Page:
    path: str  # source path, e.g. "content/blog/x.md"
    meta: dict  # public metadata (see ``data``)
    body: str  # raw Markdown (front matter removed)
    out_path: str
    url: str
    draft: bool
    tags: list = field(default_factory=list)
    date: Optional[str] = None
    layout: str = "default"

    def data(self):
        """The dict templates see as ``page`` / as items of ``pages``."""
        d = {"path": self.path, "url": self.url, "title": self.meta["title"], "date": self.date,
             "tags": list(self.tags), "draft": self.draft, "layout": self.layout}
        for key, value in self.meta.items():
            d.setdefault(key, value)
        return d


def locate(source_path):
    """``content/blog/x.md`` -> (``blog/x/index.html``, ``/blog/x/``); ``index.md`` stays ``index.html``."""
    rel = source_path[len(CONTENT_DIR):-len(".md")]
    if rel == "index" or rel.endswith("/index"):
        directory = rel[:-len("index")]
        return directory + "index.html", "/" + directory
    return rel + "/index.html", "/" + rel + "/"


def load_page(path, text):
    meta_raw, body = frontmatter.split(text, path)
    out_path, url = locate(path)
    stem = posixpath.basename(path)[:-len(".md")]
    meta = {"title": meta_raw.get("title") or stem}
    for key, value in meta_raw.items():
        if key not in RESERVED:
            meta[key] = value
    return Page(
        path=path,
        meta=meta,
        body=body,
        out_path=out_path,
        url=url,
        draft=frontmatter.parse_bool(meta_raw.get("draft", ""), path),
        tags=frontmatter.parse_tags(meta_raw.get("tags", "")),
        date=frontmatter.parse_date(meta_raw["date"], path) if meta_raw.get("date") else None,
        layout=meta_raw.get("layout") or "default",
    )


def discover(files):
    """All pages (drafts included) sorted by source path; BuildError on clashing outputs."""
    pages = [load_page(p, files[p]) for p in sorted(files) if p.startswith(CONTENT_DIR) and p.endswith(".md")]
    seen = {}
    for page in pages:
        if page.out_path in seen:
            raise BuildError(f"{page.path} and {seen[page.out_path]} both produce {page.out_path}")
        seen[page.out_path] = page.path
    return pages


def sort_for_listing(pages):
    """Dated pages newest first, ties by url; undated pages last, by url."""
    ordered = sorted(pages, key=lambda p: p.url)
    return sorted(ordered, key=lambda p: p.date or "", reverse=True)
