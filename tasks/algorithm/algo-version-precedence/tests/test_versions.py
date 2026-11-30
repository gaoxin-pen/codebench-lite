import unittest

from versions import sort_versions


class SortVersionsTest(unittest.TestCase):
    def test_numeric_not_lexical(self):
        self.assertEqual(sort_versions(["1.10.0", "1.2.0", "1.9.9"]), ["1.2.0", "1.9.9", "1.10.0"])

    def test_missing_parts_are_zero_and_stable(self):
        self.assertEqual(sort_versions(["1.2.0", "1.2", "1", "1.0.0"]), ["1", "1.0.0", "1.2.0", "1.2"])

    def test_prerelease_lower_than_release(self):
        self.assertEqual(sort_versions(["2.0.0", "2.0.0-rc.1", "1.9.0"]), ["1.9.0", "2.0.0-rc.1", "2.0.0"])

    def test_prerelease_identifier_rules(self):
        given = [
            "1.0.0", "1.0.0-rc.1", "1.0.0-beta.11", "1.0.0-beta.2", "1.0.0-beta",
            "1.0.0-alpha.beta", "1.0.0-alpha.1", "1.0.0-alpha",
        ]
        expected = [
            "1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta",
            "1.0.0-beta.2", "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0",
        ]
        self.assertEqual(sort_versions(given), expected)

    def test_numeric_identifier_lower_than_alphanumeric(self):
        self.assertEqual(sort_versions(["1.0-a", "1.0-9", "1.0-10"]), ["1.0-9", "1.0-10", "1.0-a"])

    def test_ascii_order_and_hyphen_in_identifier(self):
        self.assertEqual(sort_versions(["1.0-b", "1.0-B", "1.0-a-b", "1.0-a"]), ["1.0-B", "1.0-a", "1.0-a-b", "1.0-b"])

    def test_whitespace_preserved_in_output(self):
        self.assertEqual(sort_versions([" 2.0 ", "1.0\t"]), ["1.0\t", " 2.0 "])

    def test_input_not_modified(self):
        data = ["3.0", "1.0", "2.0"]
        sort_versions(data)
        self.assertEqual(data, ["3.0", "1.0", "2.0"])

    def test_empty_list(self):
        self.assertEqual(sort_versions([]), [])

    def test_invalid_versions_raise(self):
        for bad in ["", "1..2", "1.2.3.4", "v1.0", "1.0-", "1.0-alpha..1", "-1.0", "1.0+build", "1.a", " "]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    sort_versions(["1.0", bad])

    def test_large_numbers(self):
        self.assertEqual(sort_versions(["1.0.100000000000000000000", "1.0.99999999999999999999"]),
                         ["1.0.99999999999999999999", "1.0.100000000000000000000"])


if __name__ == "__main__":
    unittest.main()
