from .errors import UsageError


class ArgParser:
    """Parses argv lists into a dict."""

    def __init__(self):
        self._flags = []
        self._options = {}
        self._shorts = {}

    def _register_short(self, name, short):
        if short is None:
            return
        if not (isinstance(short, str) and len(short) == 1 and short.isalpha()):
            raise ValueError("short must be a single letter")
        if short in self._shorts:
            raise ValueError("short %r already used" % short)
        self._shorts[short] = name

    def add_flag(self, name, short=None):
        self._register_short(name, short)
        self._flags.append(name)
        return self

    def add_option(self, name, default=None, short=None):
        self._register_short(name, short)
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
                j = 1
                while j < len(arg):
                    name = self._shorts.get(arg[j])
                    j += 1
                    if name is None:
                        raise UsageError("unknown option -%s" % arg[j - 1])
                    if name in self._flags:
                        result[name] = True
                        continue
                    if j < len(arg):
                        result[name] = arg[j:]
                    elif i < len(argv):
                        result[name] = argv[i]
                        i += 1
                    else:
                        raise UsageError("option -%s needs a value" % arg[j - 1])
                    break
            else:
                result["args"].append(arg)
        return result
