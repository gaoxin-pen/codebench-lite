"""Syntax tree nodes (plain dataclasses, never mutated after parsing)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Optional

AGGREGATES = ("COUNT", "SUM", "MIN", "MAX", "AVG")


@dataclass(frozen=True)
class Literal:
    value: Any


@dataclass(frozen=True)
class Column:
    table: Optional[str]
    name: str


@dataclass(frozen=True)
class Unary:
    op: str  # "-" or "NOT"
    operand: Any


@dataclass(frozen=True)
class Binary:
    op: str  # + - * / = != < <= > >= AND OR
    left: Any
    right: Any


@dataclass(frozen=True)
class IsNull:
    operand: Any
    negated: bool = False  # True for IS NOT NULL


@dataclass(frozen=True)
class InList:
    operand: Any
    items: tuple
    negated: bool = False


@dataclass(frozen=True)
class Coalesce:
    args: tuple


@dataclass(frozen=True)
class Agg:
    func: str  # one of AGGREGATES
    arg: Any  # expression, or None for COUNT(*)


@dataclass(frozen=True)
class SelectItem:
    expr: Any
    alias: Optional[str] = None


@dataclass(frozen=True)
class Join:
    kind: str  # "INNER" or "LEFT"
    table: str
    alias: Optional[str]
    on: Any


@dataclass(frozen=True)
class OrderItem:
    expr: Any
    desc: bool = False


@dataclass
class Select:
    items: Optional[List[SelectItem]]  # None means SELECT *
    table: str
    alias: Optional[str]
    joins: List[Join] = field(default_factory=list)
    where: Any = None
    group_by: List[Column] = field(default_factory=list)
    having: Any = None
    order_by: List[OrderItem] = field(default_factory=list)
    limit: Optional[int] = None


@dataclass(frozen=True)
class Slot:
    """A column reference resolved by the planner: position in the joined row."""

    index: int
    name: str
