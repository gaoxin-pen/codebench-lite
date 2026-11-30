class DocError(Exception):
    """Base class for document errors."""


class PositionError(DocError):
    """A position or range is outside the text."""
