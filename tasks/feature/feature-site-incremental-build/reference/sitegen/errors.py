"""Every error raised by sitegen is a SiteError; the message names the file at fault."""


class SiteError(Exception):
    """Base class."""


class FrontMatterError(SiteError):
    """Malformed front matter."""


class TemplateError(SiteError):
    """Malformed template, missing include or include loop."""


class BuildError(SiteError):
    """Anything else that stops a build (missing layout, clashing outputs, bad site.json)."""
