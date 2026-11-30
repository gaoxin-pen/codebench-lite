import unittest

from cli import ArgParser, UsageError


def make():
    return (ArgParser().add_flag("verbose", short="v").add_flag("quiet", short="q")
            .add_flag("force").add_option("out", short="o").add_option("level", default="1"))


class LongFormTest(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(make().parse([]), {"verbose": False, "quiet": False, "force": False,
                                            "out": None, "level": "1", "args": []})

    def test_long_forms(self):
        r = make().parse(["--verbose", "--out", "a.txt", "--level=3", "x", "--force", "y"])
        self.assertTrue(r["verbose"] and r["force"])
        self.assertEqual((r["out"], r["level"], r["args"]), ("a.txt", "3", ["x", "y"]))

    def test_long_errors(self):
        for argv in (["--nope"], ["--out"], ["--verbose=1"], ["-5"]):
            with self.assertRaises(UsageError):
                make().parse(argv)

    def test_double_dash_and_lone_dash(self):
        r = make().parse(["-", "--", "-v", "--out"])
        self.assertEqual(r["args"], ["-", "-v", "--out"])
        self.assertFalse(r["verbose"])


class ShortFormTest(unittest.TestCase):
    def test_single_short_flag(self):
        r = make().parse(["-v", "file"])
        self.assertTrue(r["verbose"])
        self.assertEqual(r["args"], ["file"])

    def test_grouped_flags(self):
        r = make().parse(["-vq"])
        self.assertTrue(r["verbose"] and r["quiet"])

    def test_short_option_next_arg_and_attached(self):
        self.assertEqual(make().parse(["-o", "out.txt"])["out"], "out.txt")
        self.assertEqual(make().parse(["-oout.txt"])["out"], "out.txt")
        self.assertEqual(make().parse(["-o", "-v"])["out"], "-v")

    def test_cluster_with_option_last(self):
        r = make().parse(["-vqo", "out.txt", "pos"])
        self.assertTrue(r["verbose"] and r["quiet"])
        self.assertEqual((r["out"], r["args"]), ("out.txt", ["pos"]))
        r = make().parse(["-vofile", "pos"])
        self.assertEqual((r["verbose"], r["out"], r["args"]), (True, "file", ["pos"]))

    def test_short_errors(self):
        for argv in (["-x"], ["-vx"], ["-o"], ["-vo"], ["-f"]):
            with self.assertRaises(UsageError):
                make().parse(argv)

    def test_invalid_short_registration(self):
        for bad in ("ab", "", "1", 5):
            with self.assertRaises(ValueError):
                ArgParser().add_flag("x", short=bad)
        p = ArgParser().add_flag("a", short="a")
        with self.assertRaises(ValueError):
            p.add_option("b", short="a")
        self.assertIs(p.add_option("c", short="c"), p)


if __name__ == "__main__":
    unittest.main()
