class TemplateError(Exception):
    """Raised for any template problem."""


class UnknownFilterError(TemplateError):
    """Raised for a filter name that is not registered."""
