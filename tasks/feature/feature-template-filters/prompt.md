The `tmpl` package renders `{{ name }}` placeholders. Add filters. Existing behaviour must keep working.

Syntax: `{{ path | filter | filter:"arg" }}`. Whitespace around the path, the `|` and the filter names is ignored. A filter argument is written in double quotes after a colon; it may not contain `|`, `}` or `"`.

Filters run left to right on the value of the path (the raw value, not yet converted to a string). The final value is converted with `str()`.

Built-in filters (defined in `tmpl/filters.py` as the dict `BUILTIN`, name -> callable):
- `upper`, `lower`: `str(value)` upper/lower-cased.
- `trim`: `str(value)` with surrounding whitespace removed.
- `length`: `len(value)`.
- `default:"text"`: replaces the value with `text` when the variable is missing, or its value is `None` or `""`. Other falsy values (0, False, empty list) are kept. `default` without an argument raises `TemplateError`.

Missing variables: without a `default` filter ahead of any other filter, a missing path still raises `TemplateError`, as today. If the chain is `missing | default:"x" | upper` the result is `X`; if a filter other than `default` receives a missing value, `TemplateError` is raised.

`render(template, ctx, filters=None)`: the optional `filters` dict maps names to callables that override or extend the built-ins. A filter without an argument is called as `f(value)`; one with an argument as `f(value, arg)`. Built-ins follow the same convention.

Errors: an unknown filter name raises the new `UnknownFilterError`, a subclass of `TemplateError` defined in `tmpl/errors.py` and importable from `tmpl`. Filter names are validated before anything else in that tag is evaluated, so an unknown filter is reported even if the variable is missing. A filter name is a non-empty run of letters, digits and underscores. A filter that does not match the syntax above (for example an unterminated quote, an empty filter name as in `{{ a | }}`, or a name containing a space) raises `TemplateError`. Text without a closing `}}` is left unchanged.
