import unittest

from csvline import parse_csv_line


class ParseTest(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(parse_csv_line("a,b,c"), ["a", "b", "c"])
        self.assertEqual(parse_csv_line("single"), ["single"])

    def test_empty_and_trailing(self):
        cases = {"": [""], ",": ["", ""], "a,": ["a", ""], ",a": ["", "a"], "a,,b": ["a", "", "b"]}
        for line, want in cases.items():
            with self.subTest(line=line):
                self.assertEqual(parse_csv_line(line), want)

    def test_no_stripping(self):
        self.assertEqual(parse_csv_line(" a , b "), [" a ", " b "])

    def test_quoted_with_delimiter(self):
        self.assertEqual(parse_csv_line('"x,y",z'), ["x,y", "z"])
        self.assertEqual(parse_csv_line('z,"x,y"'), ["z", "x,y"])

    def test_escaped_quotes(self):
        self.assertEqual(parse_csv_line('"say ""hi""",1'), ['say "hi"', "1"])
        self.assertEqual(parse_csv_line('""""'), ['"'])
        self.assertEqual(parse_csv_line('""'), [""])
        self.assertEqual(parse_csv_line('"",""'), ["", ""])

    def test_quote_inside_unquoted_field(self):
        self.assertEqual(parse_csv_line('a"b,c'), ['a"b', "c"])
        self.assertEqual(parse_csv_line('a,b"'), ["a", 'b"'])

    def test_quoted_then_trailing_delimiter(self):
        self.assertEqual(parse_csv_line('"a",'), ["a", ""])

    def test_custom_delimiter(self):
        self.assertEqual(parse_csv_line("a;b,c;d", ";"), ["a", "b,c", "d"])
        self.assertEqual(parse_csv_line('"a;b";c', ";"), ["a;b", "c"])
        self.assertEqual(parse_csv_line("a\tb", "\t"), ["a", "b"])

    def test_malformed(self):
        for line in ['"abc', '"abc""', '"a"b', '"a" ,b', 'x,"abc']:
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    parse_csv_line(line)

    def test_bad_delimiter(self):
        for d in ["", ",,", '"']:
            with self.subTest(d=d):
                with self.assertRaises(ValueError):
                    parse_csv_line("a,b", d)


if __name__ == "__main__":
    unittest.main()
