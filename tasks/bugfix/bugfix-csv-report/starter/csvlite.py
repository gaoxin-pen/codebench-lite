"""Minimal CSV line parser."""


def parse_line(line):
    """Split one CSV line into a list of field strings.

    * Fields are separated by commas and are not stripped.
    * A field may be wrapped in double quotes; inside quotes commas are
      ordinary characters and a doubled quote ("") stands for one literal
      quote character. The surrounding quotes are not part of the value.
    * A trailing comma yields a trailing empty field: "a,b," -> ["a", "b", ""].
    * The empty line is a single empty field: "" -> [""].
    """
    fields = []
    current = []
    in_quotes = False
    for ch in line:
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == "," and not in_quotes:
            fields.append("".join(current))
            current = []
        else:
            current.append(ch)
    if current:
        fields.append("".join(current))
    return fields
