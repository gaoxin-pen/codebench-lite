import unittest

from tags import add_tags, make_record, normalize_tag, remove_tag


class TagsTest(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_tag("  Bug "), "bug")

    def test_make_record_normalises_and_dedupes(self):
        r = make_record("x", [" Bug", "bug", "UI", "", "  "])
        self.assertEqual(r, {"name": "x", "tags": ["bug", "ui"]})

    def test_caller_list_not_modified(self):
        given = [" Bug", "UI"]
        r = make_record("x", given)
        self.assertEqual(given, [" Bug", "UI"])
        r["tags"].append("extra")
        self.assertEqual(given, [" Bug", "UI"])

    def test_default_not_shared(self):
        a = make_record("a")
        add_tags(a, ["urgent"])
        b = make_record("b")
        self.assertEqual(b["tags"], [])
        self.assertEqual(a["tags"], ["urgent"])

    def test_records_do_not_share_lists(self):
        a = make_record("a")
        b = make_record("b")
        add_tags(a, ["one"])
        add_tags(b, ["two"])
        self.assertEqual(a["tags"], ["one"])
        self.assertEqual(b["tags"], ["two"])

    def test_add_tags_keeps_order(self):
        r = make_record("x", ["b", "a"])
        add_tags(r, ["C", "A", "d"])
        self.assertEqual(r["tags"], ["b", "a", "c", "d"])

    def test_add_tags_returns_record(self):
        r = make_record("x")
        self.assertIs(add_tags(r, ["t"]), r)

    def test_remove_tag_normalises(self):
        r = make_record("x", ["bug", "ui"])
        remove_tag(r, "  BUG ")
        self.assertEqual(r["tags"], ["ui"])

    def test_remove_missing_is_ignored(self):
        r = make_record("x", ["bug"])
        remove_tag(r, "nope")
        self.assertEqual(r["tags"], ["bug"])

    def test_generator_input(self):
        r = make_record("x", (t for t in ["A", "a", "B"]))
        self.assertEqual(r["tags"], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
