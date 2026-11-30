import unittest

from config import Config
from merge import deep_merge


class DeepMergeTest(unittest.TestCase):
    def test_recursive_merge(self):
        base = {"a": 1, "db": {"host": "h", "port": 1}}
        over = {"b": 2, "db": {"port": 2, "user": "u"}}
        self.assertEqual(
            deep_merge(base, over),
            {"a": 1, "b": 2, "db": {"host": "h", "port": 2, "user": "u"}},
        )

    def test_non_dict_replaces(self):
        self.assertEqual(deep_merge({"a": {"x": 1}}, {"a": 5}), {"a": 5})
        self.assertEqual(deep_merge({"a": 5}, {"a": {"x": 1}}), {"a": {"x": 1}})

    def test_result_shares_nothing_with_base(self):
        base = {"db": {"host": "h"}, "list": [1]}
        result = deep_merge(base, {"other": 1})
        result["db"]["host"] = "changed"
        result["list"].append(2)
        self.assertEqual(base, {"db": {"host": "h"}, "list": [1]})

    def test_result_shares_nothing_with_override(self):
        over = {"new": {"k": [1]}}
        result = deep_merge({}, over)
        result["new"]["k"].append(2)
        self.assertEqual(over, {"new": {"k": [1]}})

    def test_inputs_not_modified_by_merge(self):
        base = {"db": {"host": "h"}}
        over = {"db": {"port": 1}}
        deep_merge(base, over)
        self.assertEqual(base, {"db": {"host": "h"}})
        self.assertEqual(over, {"db": {"port": 1}})


class ConfigTest(unittest.TestCase):
    def test_layers_and_lookup(self):
        cfg = Config({"db": {"host": "a", "port": 1}}, {"db": {"port": 2}})
        self.assertEqual(cfg.get("db.host"), "a")
        self.assertEqual(cfg.get("db.port"), 2)
        self.assertEqual(cfg.get("db"), {"host": "a", "port": 2})
        self.assertEqual(cfg.get("db.nope", "dflt"), "dflt")
        self.assertEqual(cfg.get("db.host.deeper", "dflt"), "dflt")

    def test_none_value_is_not_missing(self):
        cfg = Config({"proxy": None, "n": {"x": None}})
        self.assertIsNone(cfg.get("proxy", "direct"))
        self.assertIsNone(cfg.get("n.x", "direct"))
        self.assertEqual(cfg.get("other", "direct"), "direct")

    def test_falsy_values(self):
        cfg = Config({"zero": 0, "off": False, "empty": ""})
        self.assertEqual(cfg.get("zero", 9), 0)
        self.assertIs(cfg.get("off", True), False)
        self.assertEqual(cfg.get("empty", "x"), "")

    def test_set_visible_after_read(self):
        cfg = Config({"db": {"port": 1}})
        self.assertEqual(cfg.get("db.port"), 1)
        cfg.set("db.port", 6543)
        self.assertEqual(cfg.get("db.port"), 6543)
        self.assertEqual(cfg.to_dict(), {"db": {"port": 6543}})

    def test_add_layer_visible_after_read(self):
        cfg = Config({"a": 1})
        self.assertEqual(cfg.get("a"), 1)
        cfg.add_layer({"a": 2, "b": 3})
        self.assertEqual(cfg.get("a"), 2)
        self.assertEqual(cfg.get("b"), 3)

    def test_overrides_beat_later_layers(self):
        cfg = Config({"a": 1})
        cfg.set("a", 10)
        cfg.add_layer({"a": 2})
        self.assertEqual(cfg.get("a"), 10)

    def test_set_creates_and_replaces(self):
        cfg = Config({"a": 5})
        cfg.set("x.y.z", 1)
        cfg.set("a.b", 2)
        self.assertEqual(cfg.get("x"), {"y": {"z": 1}})
        self.assertEqual(cfg.get("a"), {"b": 2})

    def test_layers_copied(self):
        layer = {"db": {"host": "h"}}
        cfg = Config(layer)
        layer["db"]["host"] = "mutated"
        self.assertEqual(cfg.get("db.host"), "h")

    def test_returned_values_are_copies(self):
        cfg = Config({"db": {"host": "h"}})
        cfg.get("db")["host"] = "x"
        cfg.to_dict()["db"]["host"] = "y"
        self.assertEqual(cfg.get("db.host"), "h")

    def test_set_does_not_alias_value(self):
        cfg = Config()
        value = {"k": 1}
        cfg.set("v", value)
        value["k"] = 2
        self.assertEqual(cfg.get("v"), {"k": 1})


if __name__ == "__main__":
    unittest.main()
