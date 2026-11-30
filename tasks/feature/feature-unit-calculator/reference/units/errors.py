class UnitsError(Exception):
    """Base class for all calculator errors."""


class ParseError(UnitsError):
    """Malformed input."""


class DimensionError(UnitsError):
    """Units of different dimensions were combined."""


class UnknownUnitError(UnitsError):
    """A unit name is not in the registry."""
