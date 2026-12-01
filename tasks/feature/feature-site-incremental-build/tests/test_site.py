import copy
import json
import unittest

from sitegen import BuildError, FrontMatterError, TemplateError, build

FILES = {
    "site.json": '{"title": "My Site", "base_url": "https://example.com/"}',
    "layouts/default.html": '<title>{{ page.title }} | {{ site.title }}</title>{% include "partials/header.html" %}'
                            '{{ content|safe }}{% include "partials/footer.html" %}',
    "layouts/post.html": '{% include "partials/header.html" %}<article>{{ content|safe }}</article>'
                         '{% if page.date %}<time>{{ page.date }}</time>{% endif %}'
                         '{% for t in page.tags %}<i>{{ t }}</i>{% endfor %}',
    "layouts/list.html": '{% include "partials/header.html" %}<ul>{% for p in pages %}'
                         '<li><a href="{{ p.url }}">{{ p.title }}</a></li>{% endfor %}</ul>',
    "layouts/wide.html": '{% include "partials/header.html" %}{% include "partials/recent.html" %}{{ content|safe }}',
    "layouts/tag.html": '<h1>{{ page.title }}</h1>{% for p in pages %}<a href="{{ p.url }}">{{ p.title }}</a>{% endfor %}',
    "partials/header.html": '<header>{% include "partials/logo.html" %}</header>',
    "partials/logo.html": "<b>{{ site.title }}</b>",
    "partials/footer.html": "<footer>(c)</footer>",
    "partials/recent.html": "<ol>{% for p in pages %}<li>{{ p.title }}</li>{% endfor %}</ol>",
    "content/index.md": "---\nlayout: list\ntitle: Home\n---\n",
    "content/about.md": "---\ntitle: About\n---\nWe are **nice**.\n",
    "content/blog/hello.md": "---\ntitle: Hello\nlayout: post\ndate: 2024-03-01\ntags: a, B\n---\n# Hi\n\nFirst post.\n",
    "content/blog/world.md": "---\ntitle: World\nlayout: post\ndate: 2024-03-05\ntags: b\n---\nSecond [link](/x/).\n",
    "content/blog/draft.md": "---\ntitle: Draft\nlayout: post\ndraft: true\ntags: secret\n---\nnot yet\n",
    "content/wide.md": "---\ntitle: Wide\nlayout: wide\n---\nwide body\n",
}

ALL = ["about/index.html", "blog/hello/index.html", "blog/world/index.html", "index.html",
       "sitemap.xml", "tags/a/index.html", "tags/b/index.html", "wide/index.html"]


def with_files(base, **changes):
    files = dict(base)
    for path, text in changes.items():
        if text is None:
            files.pop(path, None)
        else:
            files[path] = text
    return files


class Base(unittest.TestCase):
    def full(self, files):
        r = build(copy.deepcopy(files))
        self.assertEqual(r.reused, [])
        self.assertEqual(r.removed, [])
        return r

    def inc(self, files, prev_result):
        """Incremental build from a JSON round-tripped manifest; verify against a full build."""
        manifest = json.loads(json.dumps(prev_result.manifest))
        snapshot_files, snapshot_manifest = copy.deepcopy(files), copy.deepcopy(manifest)
        r = build(files, manifest)
        self.assertEqual(files, snapshot_files)
        self.assertEqual(manifest, snapshot_manifest)
        self.assertEqual(r.output, build(copy.deepcopy(files)).output)
        self.assertEqual(sorted(r.output), sorted(r.rebuilt + r.reused))
        self.assertEqual(r.rebuilt, sorted(r.rebuilt))
        self.assertEqual(r.reused, sorted(r.reused))
        self.assertFalse(set(r.removed) & set(r.output))
        json.dumps(r.manifest)
        return r

    def check(self, files, prev, rebuilt, removed=()):
        r = self.inc(files, prev)
        self.assertEqual(r.rebuilt, sorted(rebuilt))
        self.assertEqual(r.removed, sorted(removed))
        self.assertEqual(sorted(r.output), sorted(r.rebuilt + r.reused))
        return r


class FullBuildTest(Base):
    def test_outputs(self):
        r = self.full(FILES)
        self.assertEqual(sorted(r.output), ALL)
        self.assertEqual(r.rebuilt, ALL)
        o = r.output
        self.assertEqual(o["about/index.html"],
                         "<title>About | My Site</title><header><b>My Site</b></header>"
                         "<p>We are <strong>nice</strong>.</p><footer>(c)</footer>")
        self.assertEqual(o["blog/hello/index.html"],
                         "<header><b>My Site</b></header><article><h1>Hi</h1>\n<p>First post.</p></article>"
                         "<time>2024-03-01</time><i>a</i><i>b</i>")
        self.assertEqual(o["index.html"].split("<ul>")[1],
                         '<li><a href="/blog/world/">World</a></li><li><a href="/blog/hello/">Hello</a></li>'
                         '<li><a href="/">Home</a></li><li><a href="/about/">About</a></li><li><a href="/wide/">Wide</a></li></ul>')
        self.assertEqual(o["tags/b/index.html"],
                         '<h1>Tag: b</h1><a href="/blog/world/">World</a><a href="/blog/hello/">Hello</a>')
        self.assertEqual(o["sitemap.xml"],
                         '<?xml version="1.0" encoding="UTF-8"?>\n<urlset>\n'
                         '  <url><loc>https://example.com/</loc></url>\n'
                         '  <url><loc>https://example.com/about/</loc></url>\n'
                         '  <url><loc>https://example.com/blog/hello/</loc></url>\n'
                         '  <url><loc>https://example.com/blog/world/</loc></url>\n'
                         '  <url><loc>https://example.com/wide/</loc></url>\n</urlset>\n')

    def test_errors(self):
        with self.assertRaises(BuildError):
            build(with_files(FILES, **{"content/blog/hello.md": "---\nlayout: nope\n---\nx"}))
        with self.assertRaises(BuildError):
            build(with_files(FILES, **{"content/about/index.md": "x"}))
        with self.assertRaises(BuildError):
            build(with_files(FILES, **{"site.json": "[1]"}))
        with self.assertRaises(FrontMatterError):
            build(with_files(FILES, **{"content/about.md": "---\nno colon\n---\nx"}))
        with self.assertRaises(TemplateError):
            build(with_files(FILES, **{"partials/footer.html": '{% include "partials/ghost.html" %}'}))
        with self.assertRaises(TemplateError):
            build(with_files(FILES, **{"partials/logo.html": '{% include "partials/header.html" %}'}))


class ReuseTest(Base):
    def setUp(self):
        self.prev = self.full(FILES)

    def test_nothing_changed(self):
        r = self.check(FILES, self.prev, [])
        self.assertEqual(r.reused, ALL)
        r2 = self.inc(FILES, r)  # chain: manifest of an incremental build works too
        self.assertEqual(r2.reused, ALL)

    def test_unusable_previous(self):
        for prev in (None, {}, {"version": 99}, {"outputs": 1}, "x", []):
            r = build(copy.deepcopy(FILES), prev)
            self.assertEqual((r.rebuilt, r.reused, r.removed), (ALL, [], []))

    def test_body_edit_rebuilds_only_that_page(self):
        files = with_files(FILES, **{"content/blog/hello.md": FILES["content/blog/hello.md"] + "More text.\n"})
        r = self.check(files, self.prev, ["blog/hello/index.html"])
        self.assertIn("More text.", r.output["blog/hello/index.html"])

    def test_title_edit(self):
        files = with_files(FILES, **{"content/blog/hello.md": FILES["content/blog/hello.md"].replace("Hello", "Hello again")})
        r = self.check(files, self.prev, ["blog/hello/index.html", "index.html", "wide/index.html",
                                          "tags/a/index.html", "tags/b/index.html"])
        self.assertEqual(r.reused, ["about/index.html", "blog/world/index.html", "sitemap.xml"])
        self.assertIn("Hello again", r.output["tags/a/index.html"])

    def test_date_edit_reorders(self):
        files = with_files(FILES, **{"content/blog/world.md": FILES["content/blog/world.md"].replace("2024-03-05", "2024-01-05")})
        r = self.check(files, self.prev, ["blog/world/index.html", "index.html", "wide/index.html", "tags/b/index.html"])
        self.assertIn("tags/a/index.html", r.reused)
        self.assertIn("sitemap.xml", r.reused)

    def test_extra_front_matter_key(self):
        files = with_files(FILES, **{"content/about.md": FILES["content/about.md"].replace("title: About", "title: About\nsummary: hi")})
        self.check(files, self.prev, ["about/index.html", "index.html", "wide/index.html"])

    def test_tags_added_and_dropped(self):
        files = with_files(FILES, **{"content/blog/world.md": FILES["content/blog/world.md"].replace("tags: b", "tags: b, c")})
        self.check(files, self.prev, ["blog/world/index.html", "index.html", "wide/index.html",
                                      "tags/b/index.html", "tags/c/index.html"])
        files = with_files(FILES, **{"content/blog/hello.md": FILES["content/blog/hello.md"].replace("tags: a, B", "tags: B")})
        r = self.check(files, self.prev, ["blog/hello/index.html", "index.html", "wide/index.html", "tags/b/index.html"],
                       removed=["tags/a/index.html"])
        self.assertNotIn("tags/a/index.html", r.output)

    def test_template_edits_hit_only_their_include_tree(self):
        def run(path, expected):
            files = with_files(FILES, **{path: FILES[path] + "<!-- x -->"})
            self.check(files, self.prev, expected)

        run("partials/logo.html", ["about/index.html", "blog/hello/index.html", "blog/world/index.html",
                                   "index.html", "wide/index.html"])
        run("partials/header.html", ["about/index.html", "blog/hello/index.html", "blog/world/index.html",
                                     "index.html", "wide/index.html"])
        run("partials/footer.html", ["about/index.html"])
        run("partials/recent.html", ["wide/index.html"])
        run("layouts/post.html", ["blog/hello/index.html", "blog/world/index.html"])
        run("layouts/list.html", ["index.html"])
        run("layouts/tag.html", ["tags/a/index.html", "tags/b/index.html"])
        run("layouts/default.html", ["about/index.html"])

    def test_unused_template_files_do_not_matter(self):
        files = with_files(FILES, **{"layouts/unused.html": "x", "partials/other.html": "y", "README": "z"})
        r = self.check(files, self.prev, [])
        self.assertEqual(r.reused, ALL)

    def test_site_json(self):
        files = with_files(FILES, **{"site.json": '{"title": "My Site", "base_url": "https://example.org"}'})
        self.check(files, self.prev, ALL)
        files = with_files(FILES, **{"site.json": None})
        self.check(files, self.prev, ALL)

    def test_new_page(self):
        files = with_files(FILES, **{"content/news.md": "---\ntitle: News\ndate: 2024-04-01\n---\nhot\n"})
        self.check(files, self.prev, ["news/index.html", "index.html", "wide/index.html", "sitemap.xml"])
        files = with_files(FILES, **{"content/news.md": "---\ntitle: News\ntags: a\n---\nhot\n"})
        self.check(files, self.prev, ["news/index.html", "index.html", "wide/index.html", "sitemap.xml",
                                      "tags/a/index.html"])

    def test_removed_page(self):
        files = with_files(FILES, **{"content/blog/world.md": None})
        r = self.check(files, self.prev, ["index.html", "wide/index.html", "tags/b/index.html", "sitemap.xml"],
                       removed=["blog/world/index.html"])
        self.assertEqual(r.reused, ["about/index.html", "blog/hello/index.html", "tags/a/index.html"])
        files = with_files(FILES, **{"content/blog/world.md": None, "content/blog/hello.md": None})
        self.check(files, self.prev, ["index.html", "wide/index.html", "sitemap.xml"],
                   removed=["blog/hello/index.html", "blog/world/index.html", "tags/a/index.html", "tags/b/index.html"])

    def test_drafts(self):
        draft = FILES["content/blog/draft.md"]
        r = self.check(with_files(FILES, **{"content/blog/draft.md": draft + "more\n"}), self.prev, [])
        self.assertEqual(r.reused, ALL)
        r = self.check(with_files(FILES, **{"content/blog/draft.md": draft.replace("title: Draft", "title: Other\ntags: z")}),
                       self.prev, [])
        files = with_files(FILES, **{"content/blog/draft.md": draft.replace("draft: true", "draft: false")})
        r = self.check(files, self.prev, ["blog/draft/index.html", "index.html", "wide/index.html", "sitemap.xml",
                                          "tags/secret/index.html"])
        # and back to a draft: everything it produced disappears
        self.check(FILES, r, ["index.html", "wide/index.html", "sitemap.xml"],
                   removed=["blog/draft/index.html", "tags/secret/index.html"])

    def test_tag_layout_added_and_removed(self):
        files = with_files(FILES, **{"layouts/tag.html": None})
        r = self.check(files, self.prev, [], removed=["tags/a/index.html", "tags/b/index.html"])
        self.assertEqual(len(r.reused), 6)
        self.check(FILES, r, ["tags/a/index.html", "tags/b/index.html"])

    def test_include_in_untaken_branch_is_a_dependency(self):
        base = with_files(FILES, **{
            "layouts/cond.html": '{% if page.draft %}{% include "partials/extra.html" %}{% endif %}body',
            "partials/extra.html": "extra v1",
            "content/cond.md": "---\nlayout: cond\n---\nc\n",
        })
        prev = self.full(base)
        self.assertEqual(prev.output["cond/index.html"], "body")
        files = with_files(base, **{"partials/extra.html": "extra v2"})
        self.check(files, prev, ["cond/index.html"])

    def test_pages_used_only_in_a_partial_of_a_tag_layout(self):
        base = with_files(FILES, **{
            "layouts/tag.html": '<h1>{{ tag }}</h1>{% include "partials/tl.html" %}',
            "partials/tl.html": '{% for p in pages %}{{ p.title }};{% endfor %}',
        })
        prev = self.full(base)
        self.assertEqual(prev.output["tags/b/index.html"], "<h1>b</h1>World;Hello;")
        files = with_files(base, **{"content/about.md": FILES["content/about.md"].replace("About", "About us")})
        self.check(files, prev, ["about/index.html", "index.html", "wide/index.html"])
        files = with_files(base, **{"content/blog/world.md": FILES["content/blog/world.md"].replace("World", "Globe")})
        self.check(files, prev, ["blog/world/index.html", "index.html", "wide/index.html", "tags/b/index.html"])

    def test_error_with_previous(self):
        files = with_files(FILES, **{"content/about.md": "---\nlayout: nope\n---\nx"})
        with self.assertRaises(BuildError):
            build(files, self.prev.manifest)
        # the failed build changed nothing: the old manifest is still good
        self.check(FILES, self.prev, [])

    def test_sequence_of_edits_stays_consistent(self):
        files = dict(FILES)
        r = self.full(files)
        steps = [
            {"content/about.md": "---\ntitle: About\n---\nchanged\n"},
            {"content/blog/new.md": "---\ntitle: New\nlayout: post\ndate: 2024-05-01\ntags: a, d\n---\nn"},
            {"partials/footer.html": "<footer>v2</footer>"},
            {"content/blog/hello.md": None},
            {"site.json": '{"title": "Other"}'},
            {"content/blog/new.md": "---\ntitle: New\nlayout: post\ndraft: true\n---\nn"},
            {"layouts/tag.html": None},
        ]
        for change in steps:
            files = with_files(files, **change)
            r = self.inc(files, r)
        self.assertEqual(sorted(r.output), ["about/index.html", "blog/world/index.html", "index.html",
                                            "sitemap.xml", "wide/index.html"])


if __name__ == "__main__":
    unittest.main()
