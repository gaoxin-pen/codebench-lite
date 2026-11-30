from fractions import Fraction

from .errors import DimensionError, UnknownUnitError
from .registry import UNITS


class Quantity:
    """An exact amount in a named unit from the registry."""

    def __init__(self, value, unit):
        if unit not in UNITS:
            raise UnknownUnitError(unit)
        self.value = Fraction(value)
        self.unit = unit

    def to(self, unit):
        if unit not in UNITS:
            raise UnknownUnitError(unit)
        dim, factor = UNITS[self.unit]
        dim2, factor2 = UNITS[unit]
        if dim != dim2:
            raise DimensionError("%s -> %s" % (self.unit, unit))
        return Quantity(self.value * factor / factor2, unit)

    def add(self, other):
        return Quantity(self.value + other.to(self.unit).value, self.unit)

    def sub(self, other):
        return Quantity(self.value - other.to(self.unit).value, self.unit)

    def __repr__(self):
        return "Quantity(%s, %r)" % (self.value, self.unit)
