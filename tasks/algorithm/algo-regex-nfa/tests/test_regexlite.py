import random
import unittest

from regexlite import full_match


class BasicTest(unittest.TestCase):
    def test_literals_and_dot(self):
        self.assertTrue(full_match("abc", "abc"))
        self.assertFalse(full_match("abc", "abcd"))
        self.assertFalse(full_match("abc", "ab"))
        self.assertTrue(full_match("a.c", "a\nc"))
        self.assertFalse(full_match("a.c", "ac"))
        self.assertTrue(full_match("", ""))
        self.assertFalse(full_match("", "a"))

    def test_alternation_and_empty_branches(self):
        self.assertTrue(full_match("a|b", "b"))
        self.assertFalse(full_match("a|b", "ab"))
        self.assertTrue(full_match("a|", ""))
        self.assertTrue(full_match("a|", "a"))
        self.assertTrue(full_match("(|a)b", "b"))
        self.assertTrue(full_match("(|a)b", "ab"))
        self.assertFalse(full_match("(|a)b", "aab"))
        self.assertTrue(full_match("()", ""))
        self.assertTrue(full_match("ab|cd", "cd"))
        self.assertFalse(full_match("ab|cd", "abcd"))

    def test_star_plus_question(self):
        self.assertTrue(full_match("a*", ""))
        self.assertTrue(full_match("a*", "aaaa"))
        self.assertFalse(full_match("a+", ""))
        self.assertTrue(full_match("ba+", "baaa"))
        self.assertTrue(full_match("colou?r", "color"))
        self.assertTrue(full_match("colou?r", "colour"))
        self.assertFalse(full_match("colou?r", "colouur"))
        self.assertTrue(full_match(".*", "any\nthing"))
        self.assertTrue(full_match("(ab)*c", "ababc"))
        self.assertFalse(full_match("(ab)*c", "abac"))

    def test_counted_repetition(self):
        self.assertTrue(full_match("a{3}", "aaa"))
        self.assertFalse(full_match("a{3}", "aa"))
        self.assertFalse(full_match("a{3}", "aaaa"))
        self.assertTrue(full_match("a{2,}", "aaaaa"))
        self.assertFalse(full_match("a{2,}", "a"))
        self.assertTrue(full_match("a{2,4}", "aaa"))
        self.assertTrue(full_match("a{2,4}", "aaaa"))
        self.assertFalse(full_match("a{2,4}", "aaaaa"))
        self.assertTrue(full_match("a{0}b", "b"))
        self.assertFalse(full_match("a{0}b", "ab"))
        self.assertTrue(full_match("a{0,0}", ""))
        self.assertTrue(full_match("(ab){2,3}", "ababab"))
        self.assertFalse(full_match("(ab){2,3}", "abababab"))
        self.assertTrue(full_match("a{002}", "aa"))
        self.assertTrue(full_match("x{100}", "x" * 100))
        self.assertFalse(full_match("x{100}", "x" * 99))
        self.assertTrue(full_match("(a{2}){3}", "a" * 6))

    def test_stacked_quantifiers(self):
        self.assertTrue(full_match("a{2}{3}", "a" * 6))
        self.assertFalse(full_match("a{2}{3}", "a" * 5))
        self.assertTrue(full_match("a+?", ""))
        self.assertTrue(full_match("a+?", "aaa"))
        self.assertTrue(full_match("a**", "aaa"))
        self.assertFalse(full_match("a+{2}", "a"))
        self.assertTrue(full_match("a+{2}", "aa"))
        self.assertTrue(full_match("(ab{2}){2}", "abbabb"))
        self.assertFalse(full_match("(ab{2}){2}", "ababb"))

    def test_escapes(self):
        self.assertTrue(full_match(r"a\.b", "a.b"))
        self.assertFalse(full_match(r"a\.b", "axb"))
        self.assertTrue(full_match(r"\\", "\\"))
        self.assertTrue(full_match(r"\*\+\?\(\)\{\}\|", "*+?(){}|"))
        self.assertTrue(full_match(r"\a", "a"))
        self.assertTrue(full_match(r"\{2\}", "{2}"))
        self.assertTrue(full_match(r"a\*", "a*"))
        self.assertFalse(full_match(r"a\*", "aa"))
        self.assertTrue(full_match(r"\.+", "..."))

    def test_nullable_loops(self):
        self.assertTrue(full_match("(a*)*b", "b"))
        self.assertTrue(full_match("(a*)*b", "aaab"))
        self.assertFalse(full_match("(a*)*b", "aaa"))
        self.assertTrue(full_match("(a?|b?)+", "abba"))
        self.assertTrue(full_match("(a?|b?)+", ""))
        self.assertFalse(full_match("(a?|b?)+c", "abbad"))
        self.assertTrue(full_match("(){5}", ""))
        self.assertTrue(full_match("(|a)+", "aaa"))
        self.assertTrue(full_match("((a*)+)+x", "aax"))
        self.assertFalse(full_match("(a|b*)*c", "abd"))

    def test_precedence(self):
        self.assertTrue(full_match("ab*", "abbb"))
        self.assertFalse(full_match("ab*", "ababab"))
        self.assertTrue(full_match("a|bc*", "bccc"))
        self.assertFalse(full_match("a|bc*", "accc"))
        self.assertTrue(full_match("(a|b)c", "bc"))
        self.assertFalse(full_match("a|bc", "ac"))

    def test_malformed(self):
        bad = ["*a", "+", "?", "(+a)", "a|*", "(*)", "{2}", "a|{2}", "(a", "a)", ")", "(a))", "((a)",
               "a{", "a{x}", "a{,3}", "a{2", "a{2,x}", "a{ 2}", "a{2,3", "a{2,3,4}", "a}", "}", "a{}",
               "a{3,2}", "a{101}", "a{1,101}", "a{2,1}", "a\\", "(a\\", "a{-1}", "x{1}{", "(a|b"]
        for p in bad:
            with self.assertRaises(ValueError, msg=p):
                full_match(p, "")
            with self.assertRaises(ValueError, msg=p):
                full_match(p, "aaaa")
        for p in ["a{100}", "a{0,100}", "a{100,}", "a{100,100}", "(a|)", "a||b", "((()))", r"\{", r"\}", "()*"]:
            full_match(p, "")  # must not raise

    def test_malformed_even_when_unreachable(self):
        with self.assertRaises(ValueError):
            full_match("b|a{3,1}", "b")
        with self.assertRaises(ValueError):
            full_match("x(a", "zzz")
        with self.assertRaises(ValueError):
            full_match("a{2}|*", "aa")


class AgainstReTest(unittest.TestCase):
    def test_random_patterns_vs_stdlib(self):
        import re
        rnd = random.Random(1234)
        atoms = ["a", "b", ".", "(a|b)", "(ab|a)", "(a*b)", "(a|)", "(b?)"]
        quants = ["", "", "*", "+", "?", "{2}", "{1,3}", "{2,}", "{0,2}"]
        checked = 0
        for _ in range(400):
            parts = []
            for _ in range(rnd.randint(1, 4)):
                parts.append("(" + rnd.choice(atoms) + rnd.choice(quants) + ")")
            pat = "|".join("".join(parts[i::2]) for i in range(2)) if rnd.random() < 0.3 else "".join(parts)
            for _ in range(8):
                text = "".join(rnd.choice("ab") for _ in range(rnd.randint(0, 9)))
                expect = re.fullmatch(pat, text, re.S) is not None
                self.assertEqual(full_match(pat, text), expect, (pat, text))
                checked += 1
        self.assertEqual(checked, 3200)


class PerformanceTest(unittest.TestCase):
    def test_classic_blowup(self):
        n = 30
        pat = "a?" * n + "a" * n
        self.assertTrue(full_match(pat, "a" * n))
        self.assertFalse(full_match(pat, "a" * (n - 1)))
        self.assertTrue(full_match(pat, "a" * (2 * n)))
        self.assertFalse(full_match(pat, "a" * (2 * n + 1)))

    def test_nested_stars_on_long_text(self):
        text = "a" * 5000
        self.assertFalse(full_match("(a*)*b", text))
        self.assertTrue(full_match("(a*)*b", text + "b"))
        self.assertFalse(full_match("(x+x+)+y", "x" * 5000))
        self.assertTrue(full_match("(x+x+)+y", "x" * 5000 + "y"))
        self.assertFalse(full_match("(a|aa)+c", text))
        self.assertTrue(full_match("(a|aa)+c", text + "c"))

    def test_long_random_text_with_counted_loops(self):
        rnd = random.Random(1234)
        text = "".join(rnd.choice("ab") for _ in range(20000))
        self.assertTrue(full_match("(a|b)*", text))
        self.assertFalse(full_match("(a|b)*c", text))
        self.assertTrue(full_match("(a|b|ab|ba)*", text))
        self.assertTrue(full_match(".*" + text[-5:], text))
        self.assertFalse(full_match("(a|b)*" + text[-5:] + "c", text))
        short = text[:5000]
        self.assertTrue(full_match("((a|b){100}){50}", short))
        self.assertFalse(full_match("((a|b){100}){49}", short))
        self.assertFalse(full_match("((a|b){100}){50}x", short))
        self.assertTrue(full_match("(.{100}){50}", short))
        self.assertTrue(full_match("(.*a){100}", "a" * 100))
        self.assertFalse(full_match("(.*a){100}", "a" * 99))
        t = text[:3000].replace("a", "b", 3000) + "a" * 100
        self.assertTrue(full_match("(.*a){100}", t))
        self.assertFalse(full_match("(.*a){100}", "b" * 3000 + "a" * 99))
