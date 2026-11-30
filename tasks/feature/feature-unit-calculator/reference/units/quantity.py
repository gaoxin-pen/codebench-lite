from fractions import Fraction

from .errors import DimensionError, UnknownUnitError
from .registry import UNITS


class Quantity:
    """An exact amount in a named unit from the registry, or a plain number (unit None)."""

    def __init__(self, value, unit=None):
        if unit is not None and unit not in UNITS:
            raise UnknownUnitError(unit)
        self.value = Fraction(value)
        self.unit = unit

    @property
    def dimension(self):
        return None if self.unit is None else UNITS[self.unit][0]

    def to(self, unit):
        if unit not in UNITS:
            raise UnknownUnitError(unit)
        if self.unit is None:
            raise DimensionError("number -> %s" % unit)
        dim, factor = UNITS[self.unit]
        dim2, factor2 = UNITS[unit]
        if dim != dim2:
            raise DimensionError("%s -> %s" % (self.unit, unit))
        return Quantity(self.value * factor / factor2, unit)

    def _other_value(self, other):
        if self.unit is None or other.unit is None:
            if self.unit is None and other.unit is None:
                return other.value
            raise DimensionError("cannot mix number and quantity")
        return other.to(self.unit).value

    def add(self, other):
        return Quantity(self.value + self._other_value(other), self.unit)

    def sub(self, other):
        return Quantity(self.value - self._other_value(other), self.unit)

    def mul(self, other):
        if self.unit is not None and other.unit is not None:
            raise DimensionError("quantity * quantity")
        return Quantity(self.value * other.value, self.unit or other.unit)

    def div(self, other):
        if other.unit is None:
            return Quantity(self.value / other.value, self.unit)
        if self.unit is None or self.dimension != other.dimension:
            raise DimensionError("bad division")
        base_a = self.value * UNITS[self.unit][1]
        base_b = other.value * UNITS[other.unit][1]
        return Quantity(base_a / base_b, None)

    def __repr__(self):
        return "Quantity(%s, %r)" % (self.value, self.unit)
