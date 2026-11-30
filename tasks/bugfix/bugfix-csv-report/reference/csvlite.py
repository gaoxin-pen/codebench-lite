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
    i = 0
    while i < len(line):
        ch = line[i]
        if in_quotes:
            if ch == '"':
                if line[i + 1:i + 2] == '"':
                    current.append('"')
                    i += 1
                else:
                    in_quotes = False
            else:
                current.append(ch)
        elif ch == '"':
            in_quotes = True
        elif ch == ",":
            fields.append("".join(current))
            current = []
        else:
            current.append(ch)
        i += 1
    fields.append("".join(current))
    return fields
