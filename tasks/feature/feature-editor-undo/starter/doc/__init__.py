from .document import Document
from .errors import *  # noqa: F401,F403
from .errors import DocError, PositionError

__all__ = ["Document", "DocError", "PositionError"]
