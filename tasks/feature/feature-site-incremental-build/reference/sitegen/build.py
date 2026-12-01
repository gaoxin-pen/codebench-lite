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

import hashlib
import json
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


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _fp(obj):
    return _sha(json.dumps(obj, sort_keys=True))


def _template_deps(name, files, load, collection_key, collection_value):
    """Dependencies of an output rendered from template ``name`` (see module docstring)."""
    names, roots = template.analyze(name, load)
    deps = {f"file:{n}": _sha(files[n]) for n in names}
    if "pages" in roots:
        deps[collection_key] = collection_value
    return deps


def build(files, previous=None):
    """Build the site.  With a valid ``previous`` manifest only outputs whose
    dependencies changed are rendered again.

    Dependencies of an output, all compared by fingerprint:
      page          its source file, "site" (text of site.json, "" if absent), its layout
                    and every partial in the layout's include tree, and "pages" (the
                    JSON of every non-draft page's ``data()`` in listing order, i.e.
                    everything except bodies) if a template of the tree uses ``pages``
      tag page      layouts/tag.html and its include tree, "site", and "tag:<tag>" (the
                    ``data()`` of the pages with that tag) if the tree uses ``pages``
      sitemap.xml   "site" and "urls" (sorted urls of the non-draft pages)
    """
    site = load_site(files)
    site_fp = _sha(files.get("site.json", ""))
    all_pages = discover(files)
    pages = [p for p in all_pages if not p.draft]
    listing = sort_for_listing(pages)
    listing_data = [p.data() for p in listing]
    pages_fp = _fp(listing_data)
    load = _loader(files)

    old = {}
    if isinstance(previous, dict) and previous.get("version") == MANIFEST_VERSION \
            and isinstance(previous.get("outputs"), dict):
        old = previous["outputs"]

    output, records, rebuilt, reused = {}, {}, [], []

    def produce(out_path, deps, render_fn):
        if out_path in output:
            raise BuildError(f"{out_path} is produced twice")
        prev = old.get(out_path)
        if isinstance(prev, dict) and prev.get("deps") == deps and isinstance(prev.get("text"), str):
            text = prev["text"]
            reused.append(out_path)
        else:
            text = render_fn()
            rebuilt.append(out_path)
        output[out_path] = text
        records[out_path] = {"deps": deps, "text": text}

    for page in pages:
        layout = f"layouts/{page.layout}.html"
        if layout not in files:
            raise BuildError(f"{page.path}: layout {page.layout!r} not found")
        deps = _template_deps(layout, files, load, "pages", pages_fp)
        deps["site"] = site_fp
        deps[f"file:{page.path}"] = _sha(files[page.path])

        def render_page(page=page, layout=layout):
            scope = {"site": site, "page": page.data(), "pages": listing_data,
                     "content": markdown.render(page.body)}
            return template.render(layout, load, scope)

        produce(page.out_path, deps, render_page)

    if "layouts/tag.html" in files:
        for tag in sorted({t for p in pages for t in p.tags}):
            tagged = [p.data() for p in listing if tag in p.tags]
            deps = _template_deps("layouts/tag.html", files, load, f"tag:{tag}", _fp(tagged))
            deps["site"] = site_fp

            def render_tag(tag=tag, tagged=tagged):
                scope = {"site": site, "tag": tag, "content": "",
                         "page": {"title": f"Tag: {tag}", "url": f"/tags/{tag}/"}, "pages": tagged}
                return template.render("layouts/tag.html", load, scope)

            produce(f"tags/{tag}/index.html", deps, render_tag)

    urls = sorted(p.url for p in pages)
    produce("sitemap.xml", {"site": site_fp, "urls": _fp(urls)}, lambda: _sitemap(site, pages))

    removed = sorted(set(old) - set(output))
    manifest = {"version": MANIFEST_VERSION, "outputs": records}
    return BuildResult(output=output, rebuilt=sorted(rebuilt), reused=sorted(reused),
                       removed=removed, manifest=manifest)
