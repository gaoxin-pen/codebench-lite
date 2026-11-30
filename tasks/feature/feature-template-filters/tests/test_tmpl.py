import unittest

from tmpl import TemplateError, render


class LegacyTest(unittest.TestCase):
    def test_plain_and_dotted(self):
        ctx = {"user": {"name": "Ada"}, "n": 3}
        self.assertEqual(render("Hi {{ user.name }}, {{n}} items", ctx), "Hi Ada, 3 items")

    def test_missing(self):
        with self.assertRaises(TemplateError):
            render("{{ a.b }}", {"a": {}})

    def test_unclosed_left_alone(self):
        self.assertEqual(render("x {{ a", {"a": 1}), "x {{ a")


class FilterTest(unittest.TestCase):
    def test_basic_filters(self):
        ctx = {"s": "  Hello ", "items": [1, 2, 3]}
        self.assertEqual(render("{{ s | trim }}|{{ s|upper }}|{{s | lower|trim}}", ctx),
                         "Hello|  HELLO |hello")
        self.assertEqual(render("{{ items | length }}", ctx), "3")

    def test_default_cases(self):
        ctx = {"none": None, "empty": "", "zero": 0, "flag": False, "name": "x"}
        t = '{{ %s | default:"d" }}'
        self.assertEqual(render(t % "none", ctx), "d")
        self.assertEqual(render(t % "empty", ctx), "d")
        self.assertEqual(render(t % "zero", ctx), "0")
        self.assertEqual(render(t % "flag", ctx), "False")
        self.assertEqual(render(t % "name", ctx), "x")
        self.assertEqual(render(t % "ghost.deep", ctx), "d")

    def test_default_then_more_filters(self):
        self.assertEqual(render('{{ who | default:"guest" | upper }}', {}), "GUEST")

    def test_missing_with_other_filter(self):
        with self.assertRaises(TemplateError):
            render("{{ who | upper }}", {})
        with self.assertRaises(TemplateError):
            render('{{ who | upper | default:"x" }}', {})

    def test_default_without_arg(self):
        with self.assertRaises(TemplateError):
            render("{{ a | default }}", {"a": 1})

    def test_unknown_filter(self):
        from tmpl import UnknownFilterError

        with self.assertRaises(UnknownFilterError) as ctx:
            render("{{ nothere | nope }}", {})
        self.assertIsInstance(ctx.exception, TemplateError)

    def test_bad_syntax(self):
        for t in ('{{ a | default:"x }}', "{{ a | }}", "{{ a | up per }}"):
            with self.assertRaises(TemplateError):
                render(t, {"a": 1})

    def test_custom_filters(self):
        filters = {"twice": lambda v: v * 2, "pad": lambda v, n: str(v).ljust(int(n), "."),
                   "upper": lambda v: "custom"}
        self.assertEqual(render("{{ a | twice }}", {"a": 4}, filters), "8")
        self.assertEqual(render('{{ a | pad:"4" }}', {"a": "x"}, filters), "x...")
        self.assertEqual(render("{{ a | upper }}", {"a": "q"}, filters), "custom")
        self.assertEqual(render("{{ a | upper }}", {"a": "q"}), "Q")

    def test_multiple_tags_one_text(self):
        out = render('{{ a|upper }} and {{ b | default:"none" }}!', {"a": "x"})
        self.assertEqual(out, "X and none!")


if __name__ == "__main__":
    unittest.main()
