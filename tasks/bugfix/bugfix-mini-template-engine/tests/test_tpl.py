import unittest

from tpl.engine import Engine
from tpl.errors import TemplateSyntaxError


def render(src, ctx=None, **kw):
    return Engine(**kw).render(src, ctx)


class ScopeTest(unittest.TestCase):
    def test_loop_var_does_not_leak(self):
        src = "{% for item in items %}{{ item }},{% endfor %}{{ item }}"
        self.assertEqual(render(src, {"items": [1, 2], "item": "outer"}), "1,2,outer")
        self.assertEqual(render(src, {"items": [1, 2]}), "1,2,")

    def test_loop_object_does_not_leak(self):
        self.assertEqual(render("{% for x in xs %}{% endfor %}[{{ loop.index }}]", {"xs": [1]}), "[]")

    def test_nested_loops_keep_their_own_loop(self):
        src = (
            "{% for a in outer %}{% for b in inner %}{{ loop.index }}{% endfor %}"
            "|{{ a }}{{ loop.index }}/{{ loop.length }};{% endfor %}"
        )
        self.assertEqual(render(src, {"outer": "xy", "inner": [7, 8, 9]}), "123|x1/2;123|y2/2;")

    def test_loop_flags(self):
        src = "{% for x in xs %}{{ loop.index0 }}{% if loop.first %}F{% endif %}{% if loop.last %}L{% endif %} {% endfor %}"
        self.assertEqual(render(src, {"xs": "abc"}), "0F 1 2L ")

    def test_caller_context_not_modified(self):
        data = {"xs": [1, 2], "x": "keep"}
        render("{% for x in xs %}{{ x }}{% endfor %}", data)
        self.assertEqual(data, {"xs": [1, 2], "x": "keep"})

    def test_dotted_lookup(self):
        ctx = {"user": {"name": "Ann", "tags": ["a", "b"]}}
        self.assertEqual(render("{{ user.name }}-{{ user.tags.1 }}-{{ user.nope }}-{{ user.tags.5 }}", ctx), "Ann-b--")

        class P:
            title = "Dr"

        self.assertEqual(render("{{ p.title }}", {"p": P()}), "Dr")


class EscapeTest(unittest.TestCase):
    def test_escape_filter_not_double_escaped(self):
        self.assertEqual(render("{{ t|escape }}", {"t": "a & b"}), "a &amp; b")
        self.assertEqual(render("{{ t|escape|upper }}", {"t": "<i>"}), "&LT;I&GT;")

    def test_escape_filter_without_autoescape(self):
        self.assertEqual(render("{{ t|escape }}", {"t": "<"}, autoescape=False), "&lt;")

    def test_escape_of_safe_is_noop(self):
        self.assertEqual(render("{{ t|safe|escape }}", {"t": "<b>"}), "<b>")

    def test_text_filters_keep_safeness(self):
        ctx = {"h": "<b>hello world </b>"}
        self.assertEqual(render("{{ h|safe|upper }}", ctx), "<B>HELLO WORLD </B>")
        self.assertEqual(render("{{ h|safe|lower }}", ctx), "<b>hello world </b>")
        self.assertEqual(render("{{ h|safe|trim }}", {"h": "  <b>x</b>  "}), "<b>x</b>")
        self.assertEqual(render("{{ h|safe|title }}", ctx), "<b>hello World </b>")

    def test_plain_text_filters_still_escaped(self):
        ctx = {"h": "  <b>hi there</b> "}
        self.assertEqual(render("{{ h|trim }}", ctx), "&lt;b&gt;hi there&lt;/b&gt;")
        self.assertEqual(render("{{ h|upper }}", ctx), "  &lt;B&gt;HI THERE&lt;/B&gt; ")
        self.assertEqual(render("{{ h|title }}", {"h": "a<b"}), "A&lt;b")

    def test_autoescape_plain_and_off(self):
        self.assertEqual(render("{{ x }}", {"x": "<&\"'>"}), "&lt;&amp;&quot;&#39;&gt;")
        self.assertEqual(render("{{ x }}", {"x": "<"}, autoescape=False), "<")
        self.assertEqual(render("{{ n }}|{{ none }}|{{ missing }}", {"n": 5, "none": None}), "5||")


class FilterTest(unittest.TestCase):
    def test_title(self):
        self.assertEqual(render("{{ n|title }}", {"n": "o'neil sam-jones  JR"}), "O&#39;neil Sam-jones  Jr")
        self.assertEqual(render("{{ n|title }}", {"n": "hello"}), "Hello")
        self.assertEqual(render("{{ n|title }}", {"n": "3rd place"}), "3rd Place")
        self.assertEqual(render("{{ n|title }}", {"n": ""}), "")

    def test_truncate(self):
        self.assertEqual(render("{{ t|truncate:8 }}", {"t": "abcdefghij"}), "abcde...")
        self.assertEqual(render("{{ t|truncate:10 }}", {"t": "abcdefghij"}), "abcdefghij")
        self.assertEqual(render("{{ t|truncate:9 }}", {"t": "abcdefghij"}), "abcdef...")
        self.assertEqual(render("{{ t|truncate:3 }}", {"t": "abcdefghij"}), "...")
        self.assertEqual(render("{{ t|truncate:5 }}", {"t": "ab"}), "ab")
        self.assertEqual(render("{{ t|truncate:6 }}", {"t": "<<<<<<<<"}), "&lt;&lt;&lt;...")

    def test_length(self):
        self.assertEqual(render("{{ xs|length }}|{{ s|length }}|{{ d|length }}", {"xs": [1, 2], "s": "abc", "d": {1: 1}}), "2|3|1")
        self.assertEqual(render("{{ missing|length }}|{{ n|length }}", {"n": None}), "0|0")


class WhitespaceTest(unittest.TestCase):
    def test_trim_markers_on_variables(self):
        self.assertEqual(render("Hi  {{- name -}}  !", {"name": "Bob"}), "HiBob!")
        self.assertEqual(render("a \n {{ name -}}\n\t b", {"name": "X"}), "a \n Xb")
        self.assertEqual(render("a  {{- name }}  b", {"name": "X"}), "aX  b")

    def test_trim_markers_on_tags(self):
        src = "[ {% if x -%}  yes  {%- endif %} ]"
        self.assertEqual(render(src, {"x": 1}), "[ yes ]")
        src = "<ul>\n{%- for i in xs %}\n  <li>{{ i }}</li>\n{%- endfor %}\n</ul>"
        self.assertEqual(render(src, {"xs": [1, 2]}), "<ul>\n  <li>1</li>\n  <li>2</li>\n</ul>")

    def test_comments_and_negative_numbers(self):
        self.assertEqual(render("a{# note #}b{{ -5 }}", {}), "ab-5")
        self.assertEqual(render("{% if n == -1 %}neg{% endif %}", {"n": -1}), "neg")


class CacheTest(unittest.TestCase):
    def test_engines_do_not_share_autoescape(self):
        src = "{{ x }}|cache-test-1"
        on, off = Engine(autoescape=True), Engine(autoescape=False)
        self.assertEqual(on.render(src, {"x": "<"}), "&lt;|cache-test-1")
        self.assertEqual(off.render(src, {"x": "<"}), "<|cache-test-1")
        self.assertEqual(on.render(src, {"x": "<"}), "&lt;|cache-test-1")

    def test_other_order(self):
        src = "{{ x }}|cache-test-2"
        self.assertEqual(Engine(autoescape=False).render(src, {"x": "<"}), "<|cache-test-2")
        self.assertEqual(Engine(autoescape=True).render(src, {"x": "<"}), "&lt;|cache-test-2")

    def test_repeated_render_same_engine(self):
        e = Engine()
        src = "{% for x in xs %}{{ x|upper }}{% endfor %}"
        self.assertEqual(e.render(src, {"xs": "ab"}), "AB")
        self.assertEqual(e.render(src, {"xs": "cd"}), "CD")

    def test_custom_filters_per_engine(self):
        e = Engine(filters={"twice": lambda v: str(v) * 2})
        self.assertEqual(e.render("{{ x|twice }}", {"x": "ab"}), "abab")
        with self.assertRaises(TemplateSyntaxError):
            Engine().render("{{ x|twice }}", {"x": 1})


class ConditionTest(unittest.TestCase):
    def test_and_binds_tighter_than_or(self):
        src = "{% if admin or user and active %}Y{% else %}N{% endif %}"
        self.assertEqual(render(src, {"admin": True, "user": False, "active": False}), "Y")
        self.assertEqual(render(src, {"admin": False, "user": True, "active": False}), "N")
        self.assertEqual(render(src, {"admin": False, "user": True, "active": True}), "Y")
        self.assertEqual(render(src, {}), "N")

    def test_and_then_or(self):
        src = "{% if a and b or c %}Y{% else %}N{% endif %}"
        self.assertEqual(render(src, {"a": False, "b": False, "c": True}), "Y")
        self.assertEqual(render(src, {"a": True, "b": False, "c": False}), "N")
        self.assertEqual(render(src, {"a": True, "b": True, "c": False}), "Y")

    def test_not_and_compare(self):
        src = "{% if not a and b %}Y{% else %}N{% endif %}"
        self.assertEqual(render(src, {"a": False, "b": True}), "Y")
        self.assertEqual(render(src, {"a": True, "b": True}), "N")
        self.assertEqual(render('{% if s == "x" or n != 3 %}Y{% else %}N{% endif %}', {"s": "x", "n": 3}), "Y")
        self.assertEqual(render('{% if "a" in s %}Y{% else %}N{% endif %}', {"s": "cat"}), "Y")
        self.assertEqual(render("{% if x == None %}Y{% endif %}", {}), "Y")

    def test_elif_chain(self):
        src = "{% if n == 1 %}one{% elif n == 2 %}two{% elif n == 3 %}three{% else %}many{% endif %}"
        self.assertEqual([render(src, {"n": n}) for n in (1, 2, 3, 4)], ["one", "two", "three", "many"])


class ForElseTest(unittest.TestCase):
    SRC = "{% for x in xs %}{{ x }}{% else %}empty{% endfor %}"

    def test_empty_generator_renders_else(self):
        self.assertEqual(render(self.SRC, {"xs": (x for x in [])}), "empty")
        self.assertEqual(render(self.SRC, {"xs": iter([])}), "empty")

    def test_generator_with_items(self):
        self.assertEqual(render(self.SRC, {"xs": (x for x in "ab")}), "ab")
        src = "{% for x in xs %}{{ loop.index }}/{{ loop.length }}{% if loop.last %}!{% endif %} {% endfor %}"
        self.assertEqual(render(src, {"xs": iter([5, 6])}), "1/2 2/2! ")

    def test_empty_list_missing_and_none(self):
        self.assertEqual(render(self.SRC, {"xs": []}), "empty")
        self.assertEqual(render(self.SRC, {}), "empty")
        self.assertEqual(render(self.SRC, {"xs": None}), "empty")

    def test_default_and_join(self):
        self.assertEqual(render('{{ a|default:"-" }}{{ z|default:"-" }}{{ e|default:"-" }}', {"a": 0, "e": ""}), "0--")
        self.assertEqual(render('{{ xs|join:", " }}|{{ xs|length }}', {"xs": [1, 2, 3]}), "1, 2, 3|3")

    def test_syntax_errors(self):
        for bad in ("{% for x xs %}{% endfor %}", "{% if a %}x", "{% bogus %}"):
            with self.assertRaises(TemplateSyntaxError):
                render(bad, {})


if __name__ == "__main__":
    unittest.main()
