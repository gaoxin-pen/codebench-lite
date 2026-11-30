class ConfigError(Exception):
    """Raised for invalid configuration text."""

    def __init__(self, message, line=None):
        super().__init__(f"line {line}: {message}" if line is not None else message)
        self.line = line


class CycleError(ConfigError):
    """Raised when variable references form a cycle."""
