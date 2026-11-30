import unittest

from pathnorm import join, normalize


class NormalizeTest(unittest.TestCase):
    def test_already_clean(self):
        self.assertEqual(normalize("/usr/local/bin"), "/usr/local/bin")
        self.assertEqual(normalize("a/b"), "a/b")

    def test_slashes_and_dots(self):
        self.assertEqual(normalize("/a//b/./c/"), "/a/b/c")
        self.assertEqual(normalize("a/./b//"), "a/b")

    def test_dotdot_resolved(self):
        self.assertEqual(normalize("/a/b/../c"), "/a/c")
        self.assertEqual(normalize("a/b/../../c"), "c")

    def test_absolute_cannot_escape_root(self):
        self.assertEqual(normalize("/.."), "/")
        self.assertEqual(normalize("/a/../../b"), "/b")

    def test_relative_keeps_leading_dotdot(self):
        self.assertEqual(normalize("../a"), "../a")
        self.assertEqual(normalize("../../x/y"), "../../x/y")
        self.assertEqual(normalize("a/../.."), "..")
        self.assertEqual(normalize("../a/../.."), "../..")

    def test_empty_results(self):
        self.assertEqual(normalize(""), ".")
        self.assertEqual(normalize("./"), ".")
        self.assertEqual(normalize("a/.."), ".")
        self.assertEqual(normalize("/"), "/")
        self.assertEqual(normalize("///"), "/")
        self.assertEqual(normalize("/a/.."), "/")

    def test_join_relative(self):
        self.assertEqual(join("/srv/app", "static/x.css"), "/srv/app/static/x.css")
        self.assertEqual(join("/srv/app/", "../logs"), "/srv/logs")

    def test_join_absolute_replaces(self):
        self.assertEqual(join("/srv/app", "/etc/./hosts"), "/etc/hosts")

    def test_join_relative_base(self):
        self.assertEqual(join("a", "../.."), "..")


if __name__ == "__main__":
    unittest.main()
