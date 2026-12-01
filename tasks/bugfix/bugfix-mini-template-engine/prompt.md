Bug reports for our small template engine (`tpl/`, used for emails and HTML pages). The intended rules are described in the docstrings.

1. `{% for item in items %}{{ item }},{% endfor %}{{ item }}` with `{"items": [1, 2], "item": "outer"}` renders `1,2,2`; expected `1,2,outer`. A page with two nested loops prints `{{ loop.index }}` of the outer loop after the inner loop finished with the inner loop's number, and after a loop ends `{{ loop.index }}` still prints a number instead of nothing.
2. With autoescape on, `{{ text|escape }}` for `text = "a & b"` renders `a &amp;amp; b` (expected `a &amp; b`). `{{ html|safe|trim }}` comes out escaped, while `{{ html|safe|upper }}` is fine.
3. A template string that was rendered by an `Engine(autoescape=True)` and then by an `Engine(autoescape=False)` (or the other way around) is escaped according to whichever engine rendered it first: `Engine(autoescape=False).render("{{ x }}", {"x": "<"})` returns `&lt;`.
4. `{% if admin or user and active %}` with `admin=True`, `user=False`, `active=False` renders the else branch; expected the if branch.
5. A `{% for %}...{% else %}...{% endfor %}` over an exhausted/empty generator renders nothing; over an empty list it renders the else part.
6. Whitespace control: `"Hi  {{- name -}}  !"` with `name="Bob"` renders `Hi` followed by nothing for the name (the variable is looked up under a wrong name); expected `HiBob!`. The same markers on `{% ... %}` tags work.
7. `{{ items|length }}` raises `TypeError` when `items` is missing or `None` (expected `0`).
8. `{{ name|title }}` for `"o'neil sam"` renders `O'Neil Sam`; expected `O'neil Sam` (see `filters.py` for the rule).
9. `{{ text|truncate:8 }}` for `"abcdefghij"` renders `abcdefgh...` (11 characters); expected `abcde...` (exactly 8 characters; texts with at most 8 characters are untouched).

Fix the engine. Everything that already works (dotted lookups, `default`, `join`, `elif`, `not`, comparisons, autoescaping of plain text, template caching) must keep working.
