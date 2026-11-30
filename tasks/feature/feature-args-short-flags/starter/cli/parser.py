from .errors import UsageError


class ArgParser:
    """Parses argv lists into a dict.

    Flags default to False, options to their default (None unless given);
    positionals are collected under "args". Long forms: --flag, --opt value,
    --opt=value. A bare "--" ends option parsing.
    """

    def __init__(self):
        self._flags = []
        self._options = {}

    def add_flag(self, name):
        self._flags.append(name)
        return self

    def add_option(self, name, default=None):
        self._options[name] = default
        return self

    def parse(self, argv):
        result = {name: False for name in self._flags}
        result.update(self._options)
        result["args"] = []
        i = 0
        while i < len(argv):
            arg = argv[i]
            i += 1
            if arg == "--":
                result["args"].extend(argv[i:])
                break
            if arg.startswith("--"):
                name, eq, value = arg[2:].partition("=")
                if name in self._flags:
                    if eq:
                        raise UsageError("flag --%s takes no value" % name)
                    result[name] = True
                elif name in self._options:
                    if not eq:
                        if i >= len(argv):
                            raise UsageError("option --%s needs a value" % name)
                        value = argv[i]
                        i += 1
                    result[name] = value
                else:
                    raise UsageError("unknown option --%s" % name)
            elif arg.startswith("-") and arg != "-":
                raise UsageError("unknown option %s" % arg)
            else:
                result["args"].append(arg)
        return result
