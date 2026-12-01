"""The site build.

``build(files)`` takes the whole source tree as ``{path: text}`` and returns a
BuildResult whose ``output`` maps output paths to text.

Source layout
  site.json                  optional, see site.py
  content/**/*.md            pages (drafts are not built and not listed)
  layouts/<name>.html        layout of a page (front matter ``layout``, default "default")
  layouts/tag.html           optional: if present, one page per tag is generated
  partials/**                templates reachable through {% include %}

Outputs
  one HTML file per non-draft page (see pages.locate)
  tags/<tag>/index.html      per tag used by a non-draft page (needs layouts/tag.html)
  sitemap.xml                always

Template scope: ``site`` (title, base_url), ``page`` (see Page.data), ``pages``
(every non-draft page's data in listing order; on a tag page only the pages
having that tag) and, for page layouts, ``content`` (the rendered Markdown).
On a tag page ``page`` is {"title": "Tag: <tag>", "url": "/tags/<tag>/"} and
``tag`` is the tag.  Layouts render ``content`` with ``{{ content|safe }}``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import markdown, template
from .errors import BuildError, TemplateError
from .pages import discover, sort_for_listing
from .site import load_site

MANIFEST_VERSION = 1


@dataclass
class BuildResult:
    output: dict  # {output path: text}
    rebuilt: list = field(default_factory=list)  # output paths rendered in this build, sorted
    reused: list = field(default_factory=list)  # output paths taken from ``previous``, sorted
    removed: list = field(default_factory=list)  # output paths of ``previous`` that no longer exist, sorted
    manifest: dict = field(default_factory=dict)  # JSON-serialisable, pass it as ``previous`` next time


def _loader(files):
    def load(name):
        if name not in files:
            raise TemplateError(f"template not found: {name}")
        return files[name]
    return load


def _sitemap(site, pages):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<urlset>"]
    for page in sorted(pages, key=lambda p: p.url):
        lines.append(f"  <url><loc>{site['base_url']}{page.url}</loc></url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def build(files, previous=None):
    """Build the whole site.  ``previous`` is accepted for later use and ignored for now."""
    site = load_site(files)
    all_pages = discover(files)
    pages = [p for p in all_pages if not p.draft]
    listing = sort_for_listing(pages)
    load = _loader(files)
    output = {}

    for page in pages:
        layout = f"layouts/{page.layout}.html"
        if layout not in files:
            raise BuildError(f"{page.path}: layout {page.layout!r} not found")
        scope = {"site": site, "page": page.data(), "pages": [p.data() for p in listing],
                 "content": markdown.render(page.body)}
        output[page.out_path] = template.render(layout, load, scope)

    if "layouts/tag.html" in files:
        for tag in sorted({t for p in pages for t in p.tags}):
            out_path = f"tags/{tag}/index.html"
            if out_path in output:
                raise BuildError(f"{out_path} is produced by a page and by the tag listing")
            scope = {"site": site, "tag": tag, "content": "",
                     "page": {"title": f"Tag: {tag}", "url": f"/tags/{tag}/"},
                     "pages": [p.data() for p in listing if tag in p.tags]}
            output[out_path] = template.render("layouts/tag.html", load, scope)

    output["sitemap.xml"] = _sitemap(site, pages)
    return BuildResult(output=output, rebuilt=sorted(output), manifest={})
