import unittest

from globmatch import glob_match


class GlobTest(unittest.TestCase):
    def check(self, cases):
        for pattern, path, want in cases:
            with self.subTest(pattern=pattern, path=path):
                self.assertIs(glob_match(pattern, path), want)

    def test_star_and_question(self):
        self.check([
            ("*.py", "a.py", True), ("*.py", "dir/a.py", False), ("*.py", ".py", True),
            ("src/*/x.py", "src/a/x.py", True), ("src/*/x.py", "src/x.py", False),
            ("src/*/x.py", "src/a/b/x.py", False), ("a?c", "abc", True), ("a?c", "ac", False),
            ("a?c", "abbc", False), ("?", "", False), ("*", "", True), ("*", "a/b", False),
            ("*a*", "bab", True), ("*a*b*c", "xaybzc", True), ("*a*b*c", "xaybz", False),
            ("a*a*a", "aaa", True), ("a*a*a", "aa", False), ("A", "a", False),
        ])

    def test_double_star_segments(self):
        self.check([
            ("**/x.py", "x.py", True), ("**/x.py", "a/x.py", True), ("**/x.py", "a/b/x.py", True),
            ("**/x.py", "a/b/y.py", False), ("a/**", "a", True), ("a/**", "a/b/c", True),
            ("a/**", "b/c", False), ("a/**/b", "a/b", True), ("a/**/b", "a/x/y/b", True),
            ("a/**/b", "a/x/y/c", False), ("**", "", True), ("**", "a/b/c", True),
            ("**/**", "a/b", True), ("**/**/x", "x", True), ("**/*.py", "a/b/c.py", True),
            ("**/*.py", "c.py", True), ("**/*.py", "c.pyc", False), ("a/**/**/b", "a/b", True),
            ("a/**/b/**/c", "a/1/b/2/3/c", True), ("a/**/b/**/c", "a/1/c", False),
        ])

    def test_double_star_inside_segment_is_single_star(self):
        self.check([
            ("a**b", "axxb", True), ("a**b", "ab", True), ("a**b", "a/b", False),
            ("a***", "abc", True), ("a***", "a/c", False), ("x/a**/y", "x/a/y", True),
            ("x/a**/y", "x/ab/y", True), ("x/a**/y", "x/a/b/y", False),
        ])

    def test_sets(self):
        self.check([
            ("[abc]x", "bx", True), ("[abc]x", "dx", False), ("[a-c]", "b", True), ("[a-c]", "d", False),
            ("[!a-c]", "d", True), ("[!a-c]", "b", False), ("[!a]", "", False), ("[a-]", "-", True),
            ("[a-]", "a", True), ("[a-]", "b", False), ("[-a]", "-", True), ("[]]", "]", True),
            ("[]]", "x", False), ("[!]]", "x", True), ("[!]]", "]", False), ("[]a]", "a", True),
            ("[a-cx-z]q", "yq", True), ("[a-cx-z]q", "mq", False), ("[0-9]*", "7abc", True),
            ("[0-9]*", "abc", False), ("[a-a]", "a", True), ("file[0-9][0-9].txt", "file07.txt", True),
            ("file[0-9][0-9].txt", "file7.txt", False),
        ])

    def test_sets_never_cross_separator(self):
        self.check([("a[!x]b", "a/b", False), ("a?b", "a/b", False), ("[!x]", "/", False)])

    def test_escapes(self):
        self.check([
            ("\\*", "*", True), ("\\*", "a", False), ("a\\?b", "a?b", True), ("a\\?b", "axb", False),
            ("\\[a]", "[a]", True), ("\\[a]", "a", False), ("\\\\", "\\", True), ("[a\\-z]", "-", True),
            ("[a\\-z]", "b", False), ("[a\\-z]", "z", True), ("[\\]]", "]", True), ("\\**", "*abc", True),
            ("\\**", "abc", False), ("\\*\\*", "**", True), ("\\*\\*", "ab", False), ("\\*\\*", "a/b", False),
            ("[\\a-c]", "b", True), ("[a-\\c]", "c", True),
        ])

    def test_literal_bracket_and_misc(self):
        self.check([
            ("a]b", "a]b", True), ("a]b", "ab", False), ("a.b+c", "a.b+c", True), ("a.b+c", "aXb+c", False),
        ])

    def test_separators_and_empty_segments(self):
        self.check([
            ("", "", True), ("", "a", False), ("a//b", "a//b", True), ("a//b", "a/b", False),
            ("*/*", "/", True), ("/*", "/a", True), ("/*", "a", False), ("a/", "a/", True), ("a/", "a", False),
            ("a/*", "a/", True), ("*", "/", False), ("/**", "/a/b", True),
        ])

    def test_malformed_patterns(self):
        for pat in ["[abc", "[", "[!", "[]", "[!]", "[z-a]", "a\\", "[a-\\", "x/[b", "a/b\\"]:
            with self.subTest(pat=pat):
                with self.assertRaises(ValueError):
                    glob_match(pat, "anything")

    def test_validated_even_if_cannot_match(self):
        with self.assertRaises(ValueError):
            glob_match("a/b/[", "x")
        with self.assertRaises(ValueError):
            glob_match("**/[z-a]", "")
        with self.assertRaises(ValueError):
            glob_match("a\\", "b/c/d")

    def test_pathological_backtracking_is_fast(self):
        self.assertIs(glob_match("*a" * 12 + "b", "a" * 60), False)
        self.assertIs(glob_match("**/" * 10 + "z", "a/" * 40 + "y"), False)


if __name__ == "__main__":
    unittest.main()
