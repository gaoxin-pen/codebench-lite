import unittest

from config import ConfigError, parse_config


class LegacyBehaviourTest(unittest.TestCase):
    def test_comments_blank_lines_and_stripping(self):
        text = "# header\n\n  name =  demo  \n   # indented comment\nport=80\n"
        self.assertEqual(parse_config(text), {"name": "demo", "port": "80"})

    def test_last_definition_wins(self):
        self.assertEqual(parse_config("a = 1\nb = 2\na = 3"), {"a": "3", "b": "2"})

    def test_missing_equals_reports_line(self):
        with self.assertRaises(ConfigError) as ctx:
            parse_config("a = 1\n\njust words\n")
        self.assertEqual(ctx.exception.line, 3)

    def test_empty_key_reports_line(self):
        with self.assertRaises(ConfigError) as ctx:
            parse_config("a = 1\n = 2")
        self.assertEqual(ctx.exception.line, 2)


class InterpolationTest(unittest.TestCase):
    def test_simple_and_forward_reference(self):
        text = "url = http://${host}:${port}/\nhost = example.org\nport = 8080"
        self.assertEqual(parse_config(text)["url"], "http://example.org:8080/")

    def test_recursive_chain(self):
        text = "a = [${b}]\nb = <${c}>\nc = core"
        self.assertEqual(parse_config(text), {"a": "[<core>]", "b": "<core>", "c": "core"})

    def test_env_fallback_and_precedence(self):
        text = "home = ${HOME}/app\nuser = ${USER}\nUSER = local"
        result = parse_config(text, env={"HOME": "/srv", "USER": "from-env"})
        self.assertEqual(result["home"], "/srv/app")
        self.assertEqual(result["user"], "local")

    def test_env_values_are_not_expanded(self):
        self.assertEqual(parse_config("a = ${X}", env={"X": "${Y}"})["a"], "${Y}")

    def test_last_definition_counts_for_references(self):
        self.assertEqual(parse_config("v = 1\nref = ${v}\nv = 2")["ref"], "2")

    def test_dollar_escapes(self):
        text = "price = $$5 and $ and $x and end$\nraw = $${notref}"
        result = parse_config(text)
        self.assertEqual(result["price"], "$5 and $ and $x and end$")
        self.assertEqual(result["raw"], "${notref}")

    def test_unknown_name(self):
        with self.assertRaises(ConfigError) as ctx:
            parse_config("a = 1\n\nb = x${missing_name}y")
        self.assertEqual(ctx.exception.line, 3)
        self.assertIn("missing_name", str(ctx.exception))

    def test_unreferenced_values_are_checked(self):
        with self.assertRaises(ConfigError):
            parse_config("a = 1\nunused = ${nope}")

    def test_unterminated_reference(self):
        with self.assertRaises(ConfigError) as ctx:
            parse_config("a = 1\nb = ${a")
        self.assertEqual(ctx.exception.line, 2)

    def test_invalid_names(self):
        for value in ("${}", "${a b}"):
            with self.subTest(value=value):
                with self.assertRaises(ConfigError) as ctx:
                    parse_config(f"a = 1\nb = {value}")
                self.assertEqual(ctx.exception.line, 2)


class CycleTest(unittest.TestCase):
    def test_cycle_error_class(self):
        from config import CycleError
        self.assertTrue(issubclass(CycleError, ConfigError))

    def test_self_reference(self):
        from config import CycleError
        with self.assertRaises(CycleError) as ctx:
            parse_config("x = 0\na = ${a}")
        self.assertEqual(ctx.exception.line, 2)
        self.assertIn("cycle", str(ctx.exception).lower())

    def test_longer_cycle_not_referenced_elsewhere(self):
        from config import CycleError
        with self.assertRaises(CycleError) as ctx:
            parse_config("ok = fine\na = ${b}\nb = ${c}\nc = ${a}")
        self.assertIn(ctx.exception.line, (2, 3, 4))

    def test_diamond_is_not_a_cycle(self):
        text = "top = ${l}${r}\nl = ${base}\nr = ${base}\nbase = z"
        self.assertEqual(parse_config(text)["top"], "zz")


if __name__ == "__main__":
    unittest.main()
