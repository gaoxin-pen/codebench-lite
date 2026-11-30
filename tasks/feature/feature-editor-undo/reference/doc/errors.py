class DocError(Exception):
    """Base class for document errors."""


class PositionError(DocError):
    """A position or range is outside the text."""


class GroupError(DocError):
    """Group misuse (unbalanced end_group, undo while grouping)."""
