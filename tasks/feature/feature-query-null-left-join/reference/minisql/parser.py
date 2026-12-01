"""Recursive-descent parser: tokens -> ast.Select.

Expression precedence, loosest first:
    OR  <  AND  <  NOT  <  comparison  <  + -  <  * /  <  unary -  <  primary
"""

from __future__ import annotations

from . import ast
from .errors import ParseError
from .tokens import tokenize

COMPARISONS = ("=", "!=", "<", "<=", ">", ">=")


def parse(text):
    return _Parser(tokenize(text)).parse_statement()


class _Parser:
    def __init__(self, tokens):
        self.toks = tokens
        self.i = 0

    # -- helpers ---------------------------------------------------------
    @property
    def cur(self):
        return self.toks[self.i]

    def _advance(self):
        tok = self.toks[self.i]
        self.i += 1
        return tok

    def _is_kw(self, *words):
        return self.cur.kind == "KW" and self.cur.value in words

    def _is_op(self, *ops):
        return self.cur.kind == "OP" and self.cur.value in ops

    def _accept_kw(self, word):
        if self._is_kw(word):
            self.i += 1
            return True
        return False

    def _expect_kw(self, word):
        if not self._accept_kw(word):
            raise ParseError(f"expected {word}", self.cur.pos)

    def _expect_op(self, op):
        if not self._is_op(op):
            raise ParseError(f"expected {op!r}", self.cur.pos)
        self.i += 1

    def _expect_ident(self, what="identifier"):
        if self.cur.kind != "IDENT":
            raise ParseError(f"expected {what}", self.cur.pos)
        return self._advance().value

    # -- statement -------------------------------------------------------
    def parse_statement(self):
        self._expect_kw("SELECT")
        items = self._parse_items()
        self._expect_kw("FROM")
        table = self._expect_ident("table name")
        alias = self._parse_alias()
        joins = []
        while self._is_kw("JOIN", "INNER", "LEFT"):
            joins.append(self._parse_join())
        where = None
        if self._accept_kw("WHERE"):
            where = self._expr()
        group_by = []
        if self._accept_kw("GROUP"):
            self._expect_kw("BY")
            group_by.append(self._column())
            while self._is_op(","):
                self.i += 1
                group_by.append(self._column())
        having = None
        if self._accept_kw("HAVING"):
            having = self._expr()
        order_by = []
        if self._accept_kw("ORDER"):
            self._expect_kw("BY")
            order_by.append(self._order_item())
            while self._is_op(","):
                self.i += 1
                order_by.append(self._order_item())
        limit = None
        if self._accept_kw("LIMIT"):
            if self.cur.kind != "INT":
                raise ParseError("expected integer after LIMIT", self.cur.pos)
            limit = self._advance().value
        if self._is_op(";"):
            self.i += 1
        if self.cur.kind != "EOF":
            raise ParseError(f"unexpected token {self.cur.value!r}", self.cur.pos)
        return ast.Select(items, table, alias, joins, where, group_by, having, order_by, limit)

    def _parse_items(self):
        if self._is_op("*"):
            self.i += 1
            return None
        items = [self._select_item()]
        while self._is_op(","):
            self.i += 1
            items.append(self._select_item())
        return items

    def _select_item(self):
        expr = self._expr()
        alias = None
        if self._accept_kw("AS"):
            alias = self._expect_ident("alias")
        return ast.SelectItem(expr, alias)

    def _parse_alias(self):
        if self._accept_kw("AS"):
            return self._expect_ident("alias")
        if self.cur.kind == "IDENT":
            return self._advance().value
        return None

    def _parse_join(self):
        kind = "INNER"
        if self._accept_kw("LEFT"):
            kind = "LEFT"
            self._accept_kw("OUTER")
        else:
            self._accept_kw("INNER")
        self._expect_kw("JOIN")
        table = self._expect_ident("table name")
        alias = self._parse_alias()
        self._expect_kw("ON")
        return ast.Join(kind, table, alias, self._expr())

    def _order_item(self):
        expr = self._expr()
        desc = False
        if self._accept_kw("DESC"):
            desc = True
        else:
            self._accept_kw("ASC")
        return ast.OrderItem(expr, desc)

    def _column(self):
        first = self._expect_ident("column name")
        if self._is_op("."):
            self.i += 1
            return ast.Column(first, self._expect_ident("column name"))
        return ast.Column(None, first)

    # -- expressions -----------------------------------------------------
    def _expr(self):
        return self._or()

    def _or(self):
        node = self._and()
        while self._accept_kw("OR"):
            node = ast.Binary("OR", node, self._and())
        return node

    def _and(self):
        node = self._not()
        while self._accept_kw("AND"):
            node = ast.Binary("AND", node, self._not())
        return node

    def _not(self):
        if self._accept_kw("NOT"):
            return ast.Unary("NOT", self._not())
        return self._comparison()

    def _comparison(self):
        node = self._additive()
        if self._is_op(*COMPARISONS):
            op = self._advance().value
            node = ast.Binary(op, node, self._additive())
        elif self._is_kw("IN") or (self._is_kw("NOT") and self.toks[self.i + 1].kind == "KW"
                                   and self.toks[self.i + 1].value == "IN"):
            negated = self._accept_kw("NOT")
            self._expect_kw("IN")
            self._expect_op("(")
            items = [self._additive()]
            while self._is_op(","):
                self.i += 1
                items.append(self._additive())
            self._expect_op(")")
            node = ast.InList(node, tuple(items), negated)
        elif self._accept_kw("IS"):
            negated = self._accept_kw("NOT")
            self._expect_kw("NULL")
            node = ast.IsNull(node, negated)
        return node

    def _additive(self):
        node = self._term()
        while self._is_op("+", "-"):
            op = self._advance().value
            node = ast.Binary(op, node, self._term())
        return node

    def _term(self):
        node = self._unary()
        while self._is_op("*", "/"):
            op = self._advance().value
            node = ast.Binary(op, node, self._unary())
        return node

    def _unary(self):
        if self._is_op("-"):
            self.i += 1
            return ast.Unary("-", self._unary())
        return self._primary()

    def _primary(self):
        tok = self.cur
        if tok.kind == "INT" or tok.kind == "STR":
            self.i += 1
            return ast.Literal(tok.value)
        if self._accept_kw("NULL"):
            return ast.Literal(None)
        if self._is_op("("):
            self.i += 1
            node = self._expr()
            self._expect_op(")")
            return node
        if tok.kind == "IDENT":
            if tok.value.upper() in ast.AGGREGATES and self.toks[self.i + 1].value == "(" \
                    and self.toks[self.i + 1].kind == "OP":
                return self._aggregate()
            if tok.value == "coalesce" and self.toks[self.i + 1].kind == "OP" and self.toks[self.i + 1].value == "(":
                self.i += 2
                args = [self._expr()]
                while self._is_op(","):
                    self.i += 1
                    args.append(self._expr())
                self._expect_op(")")
                return ast.Coalesce(tuple(args))
            return self._column()
        raise ParseError(f"unexpected token {tok.value!r}" if tok.kind != "EOF" else "unexpected end of input",
                         tok.pos)

    def _aggregate(self):
        func = self._advance().value.upper()
        self._expect_op("(")
        if self._is_op("*"):
            if func != "COUNT":
                raise ParseError(f"{func}(*) is not allowed", self.cur.pos)
            self.i += 1
            arg = None
        else:
            arg = self._expr()
        self._expect_op(")")
        return ast.Agg(func, arg)
