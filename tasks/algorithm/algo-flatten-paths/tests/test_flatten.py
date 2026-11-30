import unittest

from flatten import flatten, unflatten

SAMPLES = [
    ({"a": {"b": 1}}, {"a.b": 1}),
    ({"a": [1, {"b": 2}]}, {"a[0]": 1, "a[1].b": 2}),
    ([5, 6], {"[0]": 5, "[1]": 6}),
    ({"m": [[1, 2], [3]]}, {"m[0][0]": 1, "m[0][1]": 2, "m[1][0]": 3}),
    ({"a": {}, "b": [], "c": None, "d": False, "e": "s"}, {"a": {}, "b": [], "c": None, "d": False, "e": "s"}),
    ({}, {"": {}}),
    ([], {"": []}),
    (7, {"": 7}),
    (None, {"": None}),
    ([[], {}, [{}]], {"[0]": [], "[1]": {}, "[2][0]": {}}),
    ({"x": {"y": {"z": [10, 20, 30]}}}, {"x.y.z[0]": 10, "x.y.z[1]": 20, "x.y.z[2]": 30}),
    ({"a": [{"b": [{"c": 1}]}]}, {"a[0].b[0].c": 1}),
]


class FlattenTest(unittest.TestCase):
    def test_samples(self):
        for obj, flat in SAMPLES:
            with self.subTest(obj=obj):
                self.assertEqual(flatten(obj), flat)

    def test_bad_keys(self):
        for obj in [{"a.b": 1}, {"a[0]": 1}, {"": 1}, {"x": {"y]": 1}}, {1: 2}, [{"a": {"b.c": 1}}]]:
            with self.subTest(obj=obj):
                with self.assertRaises(ValueError):
                    flatten(obj)

    def test_does_not_modify(self):
        obj = {"a": [1, {"b": {}}]}
        flatten(obj)
        self.assertEqual(obj, {"a": [1, {"b": {}}]})


class UnflattenTest(unittest.TestCase):
    def test_samples(self):
        for obj, flat in SAMPLES:
            with self.subTest(flat=flat):
                self.assertEqual(unflatten(flat), obj)

    def test_empty(self):
        self.assertEqual(unflatten({}), {})

    def test_leaf_values_unchanged(self):
        self.assertEqual(unflatten({"a": {"b": 1}}), {"a": {"b": 1}})
        self.assertEqual(unflatten({"a[0]": [1, 2], "a[1]": {}}), {"a": [[1, 2], {}]})

    def test_list_order_independent_of_input_order(self):
        self.assertEqual(unflatten({"a[2]": "c", "a[0]": "a", "a[1]": "b"}), {"a": ["a", "b", "c"]})
        self.assertEqual(unflatten({"a[10]": 1, **{"a[%d]" % i: 0 for i in range(10)}}), {"a": [0] * 10 + [1]})

    def test_malformed_paths(self):
        for path in [".a", "a.", "a..b", "a[", "a[]", "a[x]", "a[-1]", "a[01]", "a]", "a[0]b", "[a]", "a[0", "a b."]:
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    unflatten({path: 1})

    def test_conflicts(self):
        bad = [
            {"a": 1, "a.b": 2},
            {"a.b": 1, "a": 2},
            {"a[0]": 1, "a.b": 2},
            {"a[1]": 1},
            {"a[0]": 1, "a[2]": 2},
            {"": 1, "a": 2},
            {"a[0]": 1, "a[0][0]": 2},
            {"[0]": 1, "x": 2},
        ]
        for flat in bad:
            with self.subTest(flat=flat):
                with self.assertRaises(ValueError):
                    unflatten(flat)

    def test_roundtrip(self):
        obj = {"users": [{"name": "a", "tags": ["x", "y"], "meta": {}}, {"name": "b", "tags": [], "meta": {"k": [None]}}], "n": 3}
        self.assertEqual(unflatten(flatten(obj)), obj)


if __name__ == "__main__":
    unittest.main()
