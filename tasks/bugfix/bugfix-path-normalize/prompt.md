`normalize` and `join` in `pathnorm.py` give odd results for some inputs:

- `normalize("../a")` returns `"a"` and `normalize("a/../..")` returns `""`; relative paths that climb above their start must keep the `..` segments (`"../a"`, `".."`).
- `normalize("a/..")` and `normalize("./")` return an empty string instead of `"."`.
- `join("/srv/app", "static/x.css")` returns `"/srv/appstatic/x.css"`.

Fix both functions so they follow their docstrings.
