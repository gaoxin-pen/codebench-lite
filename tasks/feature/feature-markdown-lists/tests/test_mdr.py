import unittest

from mdr import render


class LegacyTest(unittest.TestCase):
    def test_heading_and_paragraph(self):
        self.assertEqual(render("# Hi *there*\n\nsome **bold**\ntext & more"),
                         "<h1>Hi <em>there</em></h1>\n<p>some <strong>bold</strong> text &amp; more</p>")

    def test_heading_ends_paragraph(self):
        self.assertEqual(render("abc\n## T"), "<p>abc</p>\n<h2>T</h2>")

    def test_star_emphasis_is_not_a_list(self):
        self.assertEqual(render("*em* first"), "<p><em>em</em> first</p>")


class ListTest(unittest.TestCase):
    def test_flat_bullets(self):
        self.assertEqual(render("- a\n* b\n- c"), "<ul>\n<li>a</li>\n<li>b</li>\n<li>c</li>\n</ul>")

    def test_numbered(self):
        self.assertEqual(render("1. x\n7. y"), "<ol>\n<li>x</li>\n<li>y</li>\n</ol>")

    def test_type_from_first_item(self):
        self.assertEqual(render("1. x\n- y"), "<ol>\n<li>x</li>\n<li>y</li>\n</ol>")

    def test_nested_example(self):
        self.assertEqual(render("- a\n  - b\n- c"),
                         "<ul>\n<li>a\n<ul>\n<li>b</li>\n</ul>\n</li>\n<li>c</li>\n</ul>")

    def test_deep_nesting_and_dedent(self):
        text = "- a\n  - b\n    1. c\n  - d\n- e"
        self.assertEqual(
            render(text),
            "<ul>\n<li>a\n<ul>\n<li>b\n<ol>\n<li>c</li>\n</ol>\n</li>\n<li>d</li>\n</ul>\n</li>\n<li>e</li>\n</ul>")

    def test_inline_in_items(self):
        self.assertEqual(render("- **x** <b>\n- *y*"),
                         "<ul>\n<li><strong>x</strong> &lt;b&gt;</li>\n<li><em>y</em></li>\n</ul>")

    def test_list_between_blocks(self):
        text = "intro\n- a\n- b\ntail\n\n# H\n- z"
        self.assertEqual(render(text),
                         "<p>intro</p>\n<ul>\n<li>a</li>\n<li>b</li>\n</ul>\n<p>tail</p>\n"
                         "<h1>H</h1>\n<ul>\n<li>z</li>\n</ul>")

    def test_blank_line_splits_lists(self):
        self.assertEqual(render("- a\n\n- b"), "<ul>\n<li>a</li>\n</ul>\n<ul>\n<li>b</li>\n</ul>")

    def test_dedent_below_outermost_and_indented_start(self):
        # first item indented 2, later item at 0: stays in the same (outermost) list
        self.assertEqual(render("  - a\n- b"), "<ul>\n<li>a</li>\n<li>b</li>\n</ul>")


if __name__ == "__main__":
    unittest.main()
