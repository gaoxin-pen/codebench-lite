"""Error types. Every failure of the engine must be a SqlError subclass."""


class SqlError(Exception):
    """Base class of all errors raised by minisql."""


class ParseError(SqlError):
    """The SQL text is malformed (raised by the tokenizer and the parser)."""

    def __init__(self, message, pos=None):
        self.pos = pos
        super().__init__(message if pos is None else f"{message} at position {pos}")


class ExecError(SqlError):
    """The statement is well formed but cannot be planned or executed."""
