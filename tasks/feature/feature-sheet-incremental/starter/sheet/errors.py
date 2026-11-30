class SheetError(Exception):
    """Base class for spreadsheet errors."""


class FormulaError(SheetError):
    """A formula could not be parsed."""


class CycleError(SheetError):
    """Cells depend on each other in a loop."""
