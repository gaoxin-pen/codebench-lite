import unittest

from buildorder import build_order, affected_by

APP = {"app": ["lib", "util"], "lib": ["core"], "util": ["core"], "docs": []}


class BuildOrderTest(unittest.TestCase):
    def test_diamond(self):
        self.assertEqual(build_order({"app": ["lib", "util"], "lib": ["core"], "util": ["core"]}),
                         ["core", "lib", "util", "app"])

    def test_smallest_available_first(self):
        self.assertEqual(build_order({"b": ["a"], "c": []}), ["a", "b", "c"])
        self.assertEqual(build_order({"z": [], "y": ["x"], "a": ["z"]}), ["x", "y", "z", "a"])

    def test_not_depth_first(self):
        deps = {"a": ["m"], "b": [], "c": ["b"], "m": ["z"]}
        self.assertEqual(build_order(deps), ["b", "c", "z", "m", "a"])

    def test_independent_names_sorted_plain_string_order(self):
        self.assertEqual(build_order({"b": [], "a": [], "B": [], "10": [], "9": []}), ["10", "9", "B", "a", "b"])

    def test_prerequisite_only_names_included(self):
        self.assertEqual(build_order({"t": ["x", "y"]}), ["x", "y", "t"])

    def test_duplicates_and_empty(self):
        self.assertEqual(build_order({"t": ["a", "a", "a"]}), ["a", "t"])
        self.assertEqual(build_order({}), [])

    def test_cycles(self):
        for deps in [{"a": ["b"], "b": ["a"]}, {"a": ["a"]}, {"a": ["b"], "b": ["c"], "c": ["a"], "d": []},
                     {"x": ["a"], "a": ["b"], "b": ["a"]}]:
            with self.subTest(deps=deps):
                with self.assertRaises(ValueError):
                    build_order(deps)

    def test_input_not_modified(self):
        deps = {"b": ["a", "a"], "c": ["b"]}
        build_order(deps)
        self.assertEqual(deps, {"b": ["a", "a"], "c": ["b"]})


class AffectedByTest(unittest.TestCase):
    def test_transitive(self):
        self.assertEqual(affected_by(APP, "core"), ["app", "core", "lib", "util"])
        self.assertEqual(affected_by(APP, "lib"), ["app", "lib"])

    def test_leaf_and_isolated(self):
        self.assertEqual(affected_by(APP, "app"), ["app"])
        self.assertEqual(affected_by(APP, "docs"), ["docs"])

    def test_prerequisite_only_name(self):
        self.assertEqual(affected_by({"t": ["x"], "u": ["t"], "v": []}, "x"), ["t", "u", "x"])

    def test_unknown(self):
        with self.assertRaises(ValueError):
            affected_by(APP, "nope")


if __name__ == "__main__":
    unittest.main()
