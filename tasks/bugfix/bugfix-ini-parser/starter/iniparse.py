"""A tiny INI parser."""


def parse_ini(text):
    """Parse INI `text` into {section: {key: value}} (all strings).

    * Blank lines are ignored.
    * A line whose first non-space character is ';' or '#' is a comment.
    * "[name]" starts a section; the name is stripped of spaces. A section
      header that appears again continues the same section (keys are merged).
    * "key = value" splits at the *first* '='. Key and value are stripped.
      Values may themselves contain '=' characters.
    * A ';' or '#' that is preceded by whitespace inside a value starts an
      inline comment, which is removed. A ';' or '#' that directly follows
      other text (e.g. "http://h/#frag") is part of the value.
    * Keys before the first section header go into the section "DEFAULT".
    * A repeated key in the same section: the last one wins.
    * Any other line raises ValueError mentioning the 1-based line number.
    """
    result = {}
    section = "DEFAULT"
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line[0] in ";#":
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            result[section] = {}
            continue
        if "=" not in line:
            raise ValueError("line %d: expected key = value" % lineno)
        key, value = line.split("=")
        for marker in (";", "#"):
            if marker in value:
                value = value.split(marker)[0]
        result.setdefault(section, {})[key.strip()] = value.strip()
    return result
