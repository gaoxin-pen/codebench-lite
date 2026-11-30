import unittest

from iniparse import parse_ini


class IniTest(unittest.TestCase):
    def test_basic(self):
        text = "[a]\nx = 1\ny=2\n[b]\nz = hello world\n"
        self.assertEqual(parse_ini(text), {"a": {"x": "1", "y": "2"}, "b": {"z": "hello world"}})

    def test_comments_and_blank_lines(self):
        text = "; top\n\n[s]\n  # note\nk = v\n"
        self.assertEqual(parse_ini(text), {"s": {"k": "v"}})

    def test_value_with_equals(self):
        text = "[net]\nurl = http://example.com/?a=1&b=2\n"
        self.assertEqual(parse_ini(text)["net"]["url"], "http://example.com/?a=1&b=2")

    def test_inline_comment_needs_whitespace(self):
        text = "[s]\na = x ; comment\nb = y\t# other\nc = http://h/#frag\nd = a;b\n"
        self.assertEqual(
            parse_ini(text)["s"],
            {"a": "x", "b": "y", "c": "http://h/#frag", "d": "a;b"},
        )

    def test_value_only_comment(self):
        self.assertEqual(parse_ini("[s]\nk = ; nothing\n")["s"]["k"], "")

    def test_default_section(self):
        text = "top = 1\n[s]\nk = 2\n"
        self.assertEqual(parse_ini(text), {"DEFAULT": {"top": "1"}, "s": {"k": "2"}})

    def test_repeated_section_merges(self):
        text = "[a]\nx = 1\n[b]\ny = 2\n[a]\nz = 3\n"
        self.assertEqual(parse_ini(text)["a"], {"x": "1", "z": "3"})

    def test_last_key_wins(self):
        self.assertEqual(parse_ini("[a]\nx = 1\nx = 2\n")["a"]["x"], "2")

    def test_section_name_stripped_and_empty_section(self):
        self.assertEqual(parse_ini("[ spaced ]\n[empty]\n"), {"spaced": {}, "empty": {}})

    def test_bad_line(self):
        with self.assertRaises(ValueError) as ctx:
            parse_ini("[a]\nx = 1\njunk\n")
        self.assertIn("3", str(ctx.exception))

    def test_empty_text(self):
        self.assertEqual(parse_ini(""), {})


if __name__ == "__main__":
    unittest.main()
