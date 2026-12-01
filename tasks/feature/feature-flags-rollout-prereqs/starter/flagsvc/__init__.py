"""flagsvc: a tiny feature-flag evaluation service."""

from .context import Context
from .errors import ConfigError, FlagError, UnknownFlag
from .evaluator import Decision
from .service import FlagService

__all__ = ["FlagService", "Context", "Decision", "FlagError", "ConfigError", "UnknownFlag"]
