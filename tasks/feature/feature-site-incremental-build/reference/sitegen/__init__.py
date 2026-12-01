"""sitegen: a tiny static site generator."""

from .build import BuildResult, build
from .errors import BuildError, FrontMatterError, SiteError, TemplateError

__all__ = ["build", "BuildResult", "SiteError", "BuildError", "FrontMatterError", "TemplateError"]
