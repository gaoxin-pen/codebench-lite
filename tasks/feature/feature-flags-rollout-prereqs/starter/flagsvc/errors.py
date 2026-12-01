"""Error types. Public functions raise only these."""


class FlagError(Exception):
    """Base class."""


class ConfigError(FlagError):
    """The configuration document is invalid; the message says where."""


class UnknownFlag(FlagError, KeyError):
    """No flag with that key exists."""

    def __str__(self):
        return f"unknown flag: {self.args[0]!r}"
