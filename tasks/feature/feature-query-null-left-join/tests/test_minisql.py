import unittest

from minisql import Database, ExecError, ParseError, SqlError, format_table


def make_db():
    db = Database()
    db.create_table("customers", ["id", "name", "region"])
    db.insert("customers", (1, "Ann", "east"), (2, "Bob", "west"), (3, "Cy", None), (4, "Di", "east"))
    db.create_table("orders", ["id", "customer_id", "total", "note"])
    db.insert("orders",
              (10, 1, 50, "a"), (11, 1, None, None), (12, 2, 20, "b"),
              (13, 2, 30, None), (14, 9, 99, "orphan"))
    db.create_table("items", ["order_id", "sku"])
    db.insert("items", (10, "x"), (10, "y"), (12, "z"))
    return db


class InnerBehaviourTest(unittest.TestCase):
    def setUp(self):
        self.db = make_db()

    def q(self, sql):
        return self.db.execute(sql)

    def test_inner_join_group_order(self):
        r = self.q("SELECT c.name, COUNT(*) AS n, SUM(o.total) AS s FROM customers c "
                   "JOIN orders o ON o.customer_id = c.id WHERE o.id > 10 GROUP BY c.name ORDER BY n DESC, c.name")
        self.assertEqual(r.columns, ["name", "n", "s"])
        self.assertEqual(r.rows, [("Bob", 2, 50), ("Ann", 1, None)])

    def test_star_and_limit_and_names(self):
        r = self.q("select * from customers order by id desc limit 2")
        self.assertEqual(r.columns, ["id", "name", "region"])
        self.assertEqual([x[0] for x in r.rows], [4, 3])
        r = self.q("SELECT MAX(id), id + 1 FROM orders WHERE id < 0 GROUP BY id")
        self.assertEqual(r.rows, [])
        self.assertEqual(r.columns, ["max", "?column?"])

    def test_errors_remain(self):
        for sql, exc in [
            ("SELECT id FROM customers c JOIN orders o ON o.customer_id = c.id", ExecError),
            ("SELECT name, COUNT(*) FROM customers", ExecError),
            ("SELECT * FROM customers WHERE COUNT(*) > 1", ExecError),
            ("SELECT * FROM customers WHERE name > 3", ExecError),
            ("SELECT 1 / 0 FROM customers", ExecError),
            ("SELECT * FROM nope", ExecError),
            ("SELECT FROM customers", ParseError),
            ("SELECT * FROM customers WHERE name = 'x", ParseError),
        ]:
            with self.assertRaises(exc, msg=sql):
                self.q(sql)
            with self.assertRaises(SqlError):
                self.q(sql)

    def test_format_plain(self):
        r = self.q("SELECT id, name FROM customers WHERE id < 3")
        self.assertEqual(format_table(r), "id | name\n---+-----\n1  | Ann\n2  | Bob")


class NullLogicTest(unittest.TestCase):
    def setUp(self):
        self.db = make_db()

    def rows(self, sql):
        return self.db.execute(sql).rows

    def test_null_literal_and_is_null(self):
        self.assertEqual(self.rows("SELECT id FROM customers WHERE region IS NULL"), [(3,)])
        self.assertEqual(self.rows("SELECT id FROM customers WHERE region IS NOT NULL ORDER BY id"), [(1,), (2,), (4,)])
        self.assertEqual(self.rows("select NULL, null is null, 1 is not null from customers limit 1"),
                         [(None, True, True)])
        self.assertEqual(self.rows("SELECT id FROM orders WHERE total + 1 IS NULL"), [(11,)])
        self.assertEqual(self.rows("SELECT id FROM orders WHERE NOT note IS NULL AND id < 13"), [(10,), (12,)])

    def test_comparisons_with_null_are_unknown(self):
        self.assertEqual(self.rows("SELECT id FROM customers WHERE region = NULL"), [])
        self.assertEqual(self.rows("SELECT id FROM customers WHERE NULL = NULL"), [])
        self.assertEqual(self.rows("SELECT id FROM customers WHERE region != 'east' ORDER BY id"), [(2,)])
        self.assertEqual(self.rows("SELECT id FROM customers WHERE NOT region = 'east' ORDER BY id"), [(2,)])
        self.assertEqual(self.rows("SELECT total > 25 FROM orders ORDER BY id LIMIT 2"), [(True,), (None,)])
        self.assertEqual(self.rows("SELECT -total, total * 2, total - total FROM orders WHERE id = 11"),
                         [(None, None, None)])

    def test_three_valued_and_or(self):
        sql = "SELECT %s FROM customers WHERE id = 1"
        cases = {
            "NULL AND 1 = 2": False, "1 = 2 AND NULL": False, "NULL AND 1 = 1": None,
            "NULL OR 1 = 1": True, "1 = 1 OR NULL": True, "NULL OR 1 = 2": None,
            "NOT NULL": None, "NULL AND NULL": None, "1 = 1 AND 2 = 2": True,
        }
        for expr, want in cases.items():
            self.assertEqual(self.rows(sql % expr), [(want,)], expr)

    def test_aggregates_ignore_null(self):
        r = self.db.execute("SELECT COUNT(*), COUNT(total), COUNT(note), SUM(total), MIN(total), MAX(total), AVG(total) FROM orders")
        self.assertEqual(r.rows, [(5, 4, 3, 199, 20, 99, 199 / 4)])
        r = self.db.execute("SELECT COUNT(*), COUNT(total), SUM(total), MIN(total), MAX(total), AVG(total) FROM orders WHERE total IS NULL")
        self.assertEqual(r.rows, [(1, 0, None, None, None, None)])
        r = self.db.execute("SELECT COUNT(*), COUNT(id), SUM(id), AVG(id) FROM orders WHERE id < 0")
        self.assertEqual(r.rows, [(0, 0, None, None)])
        self.assertIsInstance(self.rows("SELECT AVG(id) FROM orders")[0][0], float)

    def test_group_by_null_and_order_by_null(self):
        self.assertEqual(self.rows("SELECT region, COUNT(*) FROM customers GROUP BY region"),
                         [("east", 2), ("west", 1), (None, 1)])
        self.assertEqual(self.rows("SELECT total FROM orders ORDER BY total"), [(None,), (20,), (30,), (50,), (99,)])
        self.assertEqual(self.rows("SELECT total FROM orders ORDER BY total DESC"), [(99,), (50,), (30,), (20,), (None,)])
        self.assertEqual(self.rows("SELECT id FROM orders ORDER BY note DESC, id DESC"),
                         [(14,), (12,), (10,), (13,), (11,)])
        self.assertEqual(self.rows("SELECT id FROM orders ORDER BY note, id DESC"),
                         [(13,), (11,), (10,), (12,), (14,)])

    def test_parse_errors(self):
        for sql in ["SELECT * FROM customers WHERE id IS 5",
                    "SELECT * FROM customers LEFT customers",
                    "SELECT * FROM customers WHERE id IS NOT",
                    "SELECT * FROM customers LEFT JOIN orders"]:
            with self.assertRaises(ParseError, msg=sql):
                self.db.execute(sql)

    def test_format_null(self):
        r = self.db.execute("SELECT id, region FROM customers WHERE id IN_ORDER".replace(" IN_ORDER", " >= 3 ORDER BY id"))
        self.assertEqual(format_table(r), "id | region\n---+-------\n3  | NULL\n4  | east")


class LeftJoinTest(unittest.TestCase):
    def setUp(self):
        self.db = make_db()

    def rows(self, sql):
        return self.db.execute(sql).rows

    def test_basic_left_join_order(self):
        r = self.rows("SELECT c.id, o.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id")
        self.assertEqual(r, [(1, 10), (1, 11), (2, 12), (2, 13), (3, None), (4, None)])
        r2 = self.rows("SELECT c.id, o.id FROM customers c LEFT OUTER JOIN orders o ON o.customer_id = c.id")
        self.assertEqual(r, r2)

    def test_star_columns_null_extended(self):
        r = self.db.execute("SELECT * FROM customers c left join orders o ON o.customer_id = c.id WHERE c.id = 3")
        self.assertEqual(r.columns, ["id", "name", "region", "id", "customer_id", "total", "note"])
        self.assertEqual(r.rows, [(3, "Cy", None, None, None, None, None)])

    def test_where_is_after_join(self):
        sql = "SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL ORDER BY c.name"
        self.assertEqual(self.rows(sql), [("Cy",), ("Di",)])
        sql = "SELECT c.name, o.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.total > 25 ORDER BY o.id"
        self.assertEqual(self.rows(sql), [("Ann", 10), ("Bob", 13)])
        sql = "SELECT c.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL OR o.total IS NULL ORDER BY c.id"
        self.assertEqual(self.rows(sql), [(1,), (3,), (4,)])
        sql = "SELECT c.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.note IS NULL AND o.id IS NOT NULL"
        self.assertEqual(self.rows(sql), [(1,), (2,)])

    def test_on_condition_does_not_drop_left_rows(self):
        sql = ("SELECT c.id, o.id FROM customers c LEFT JOIN orders o "
               "ON o.customer_id = c.id AND o.total > 25 ORDER BY c.id, o.id")
        self.assertEqual(self.rows(sql), [(1, 10), (2, 13), (3, None), (4, None)])
        sql = "SELECT c.id, o.id FROM customers c LEFT JOIN orders o ON 1 = 2 ORDER BY c.id"
        self.assertEqual(self.rows(sql), [(1, None), (2, None), (3, None), (4, None)])

    def test_left_conjuncts_still_filter_left(self):
        sql = ("SELECT c.id, o.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id "
               "WHERE c.region = 'east' AND o.id IS NULL")
        self.assertEqual(self.rows(sql), [(4, None)])

    def test_null_keys_never_match(self):
        db = Database()
        db.create_table("a", ["k"])
        db.create_table("b", ["k", "v"])
        db.insert("a", (None,), (1,))
        db.insert("b", (None, "n"), (1, "one"))
        self.assertEqual(db.execute("SELECT a.k, b.v FROM a LEFT JOIN b ON a.k = b.k").rows,
                         [(None, None), (1, "one")])
        self.assertEqual(db.execute("SELECT a.k, b.v FROM a JOIN b ON a.k = b.k").rows, [(1, "one")])

    def test_aggregates_over_left_join(self):
        sql = ("SELECT c.name, COUNT(*) AS rows_, COUNT(o.id) AS orders, SUM(o.total) AS spent "
               "FROM customers c LEFT JOIN orders o ON o.customer_id = c.id GROUP BY c.name ORDER BY c.name")
        self.assertEqual(self.rows(sql), [("Ann", 2, 2, 50), ("Bob", 2, 2, 50), ("Cy", 1, 0, None), ("Di", 1, 0, None)])
        sql = ("SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id "
               "GROUP BY c.name ORDER BY COUNT(o.id), c.name DESC")
        self.assertEqual(self.rows(sql), [("Di",), ("Cy",), ("Bob",), ("Ann",)])
        sql = "SELECT o.customer_id, COUNT(*) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id GROUP BY o.customer_id"
        self.assertEqual(self.rows(sql), [(1, 2), (2, 2), (None, 2)])

    def test_chained_joins(self):
        sql = ("SELECT c.id, o.id, i.sku FROM customers c LEFT JOIN orders o ON o.customer_id = c.id "
               "LEFT JOIN items i ON i.order_id = o.id ORDER BY c.id, o.id, i.sku")
        self.assertEqual(self.rows(sql), [
            (1, 10, "x"), (1, 10, "y"), (1, 11, None), (2, 12, "z"), (2, 13, None), (3, None, None), (4, None, None)])
        sql = ("SELECT c.id, o.id, i.sku FROM customers c LEFT JOIN orders o ON o.customer_id = c.id "
               "JOIN items i ON i.order_id = o.id ORDER BY c.id, o.id, i.sku")
        self.assertEqual(self.rows(sql), [(1, 10, "x"), (1, 10, "y"), (2, 12, "z")])
        sql = ("SELECT c.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id "
               "JOIN items i ON i.order_id = o.id WHERE i.sku = 'z'")
        self.assertEqual(self.rows(sql), [(2,)])
        sql = ("SELECT o.id, i.sku FROM orders o JOIN customers c ON c.id = o.customer_id "
               "LEFT JOIN items i ON i.order_id = o.id WHERE c.name = 'Bob' AND i.sku IS NULL")
        self.assertEqual(self.rows(sql), [(13, None)])

    def test_alias_scoping_errors(self):
        for sql in ["SELECT * FROM customers c LEFT JOIN orders c ON 1 = 1",
                    "SELECT * FROM customers c LEFT JOIN orders o ON o.customer_id = x.id",
                    "SELECT * FROM customers c LEFT JOIN orders o ON o.customer_id = i.order_id LEFT JOIN items i ON 1 = 1",
                    "SELECT * FROM customers c LEFT JOIN orders o ON COUNT(*) > 1",
                    "SELECT id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id"]:
            with self.assertRaises(ExecError, msg=sql):
                self.db.execute(sql)

    def test_format_left_join(self):
        r = self.db.execute("SELECT c.name, o.total FROM customers c LEFT JOIN orders o ON o.customer_id = c.id "
                            "WHERE c.id >= 2 AND c.id < 4 ORDER BY c.id, o.id")
        self.assertEqual(format_table(r), "name | total\n-----+------\nBob  | 20\nBob  | 30\nCy   | NULL")


class ExtraTest(unittest.TestCase):
    def setUp(self):
        self.db = make_db()
        self.db.create_table("v", ["x"])
        self.db.insert("v", (1,), (1,), (2,), (None,))

    def rows(self, sql):
        return self.db.execute(sql).rows

    def test_in_semantics(self):
        r = self.rows("SELECT 1 IN (1, NULL), 2 IN (1, NULL), 2 NOT IN (1, NULL), NULL IN (1), NULL NOT IN (1), "
                      "1 NOT IN (2, 3), 3 IN (1 + 2), 'x' IN ('y', 'x'), 5 NOT IN (5) FROM customers LIMIT 1")
        self.assertEqual(r, [(True, None, None, None, None, True, True, True, False)])
        self.assertEqual(self.rows("SELECT 1 IN (1, 'a') FROM customers LIMIT 1"), [(True,)])
        self.assertEqual(self.rows("SELECT NULL IN ('a', 1) FROM customers LIMIT 1"), [(None,)])
        with self.assertRaises(ExecError):
            self.rows("SELECT 1 IN ('a') FROM customers")
        with self.assertRaises(ExecError):
            self.rows("SELECT 1 IN ('a', 1) FROM customers")
        for bad in ["SELECT 1 IN () FROM customers", "SELECT 1 IN 1 FROM customers", "SELECT 1 NOT 2 FROM customers",
                    "SELECT COALESCE() FROM customers"]:
            with self.assertRaises(ParseError, msg=bad):
                self.rows(bad)

    def test_in_with_joins_and_pushdown(self):
        base = "SELECT c.id, o.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE %s ORDER BY c.id, o.id"
        self.assertEqual(self.rows(base % "c.id IN (1, 3)"), [(1, 10), (1, 11), (3, None)])
        self.assertEqual(self.rows(base % "o.id IN (10, 12)"), [(1, 10), (2, 12)])
        self.assertEqual(self.rows(base % "o.id NOT IN (10, 11, 12)"), [(2, 13)])
        self.assertEqual(self.rows(base % "o.customer_id IN (1) OR o.id IS NULL"), [(1, 10), (1, 11), (3, None), (4, None)])
        self.assertEqual(self.rows(base % "c.id + 1 IN (o.customer_id + 1, 5)"), [(1, 10), (1, 11), (2, 12), (2, 13), (4, None)])
        self.assertEqual(self.rows(base % "o.id NOT IN (10) AND c.id IN (1, 2, 3)"), [(1, 11), (2, 12), (2, 13)])

    def test_coalesce(self):
        r = self.db.execute("SELECT c.name, COALESCE(o.total, 0) AS t FROM customers c "
                            "LEFT JOIN orders o ON o.customer_id = c.id ORDER BY c.id, o.id")
        self.assertEqual(r.columns, ["name", "t"])
        self.assertEqual(r.rows, [("Ann", 50), ("Ann", 0), ("Bob", 20), ("Bob", 30), ("Cy", 0), ("Di", 0)])
        r = self.db.execute("SELECT coalesce(NULL, NULL), CoAlEsCe(region, 'none'), COALESCE(1, 1 / 0) FROM customers WHERE id = 3")
        self.assertEqual(r.columns, ["coalesce", "coalesce", "coalesce"])
        self.assertEqual(r.rows, [(None, "none", 1)])
        sql = ("SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id "
               "WHERE COALESCE(o.id, 0) = 0 ORDER BY c.name")
        self.assertEqual(self.rows(sql), [("Cy",), ("Di",)])
        sql = ("SELECT c.name, COUNT(*) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id "
               "GROUP BY c.name ORDER BY COALESCE(SUM(o.total), -1), c.name")
        self.assertEqual(self.rows(sql), [("Cy", 1), ("Di", 1), ("Ann", 2), ("Bob", 2)])
        self.assertEqual(self.rows("SELECT COALESCE(note, 'n/a') FROM orders WHERE id IN (10, 11) ORDER BY id"),
                         [("a",), ("n/a",)])

    def test_having(self):
        r = self.rows("SELECT customer_id, COUNT(*) AS n FROM orders GROUP BY customer_id HAVING COUNT(*) > 1 ORDER BY customer_id")
        self.assertEqual(r, [(1, 2), (2, 2)])
        base = ("SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id GROUP BY c.name "
                "HAVING %s ORDER BY c.name")
        self.assertEqual(self.rows(base % "SUM(o.total) > 40"), [("Ann",), ("Bob",)])
        self.assertEqual(self.rows(base % "COUNT(o.id) = 0"), [("Cy",), ("Di",)])
        self.assertEqual(self.rows(base % "MAX(o.total) IS NULL"), [("Cy",), ("Di",)])
        self.assertEqual(self.rows(base % "c.name != 'Ann' AND COUNT(*) IN (1, 2)"), [("Bob",), ("Cy",), ("Di",)])
        self.assertEqual(self.rows(base % "NOT SUM(o.total) > 40"), [])
        self.assertEqual(self.rows(base % "COALESCE(SUM(o.total), 0) = 0 OR AVG(o.total) = 25"),
                         [("Bob",), ("Cy",), ("Di",)])
        self.assertEqual(self.rows("SELECT COUNT(*) FROM orders HAVING COUNT(*) > 100"), [])
        self.assertEqual(self.rows("SELECT COUNT(*) FROM orders HAVING COUNT(*) > 1"), [(5,)])
        sql = ("SELECT customer_id FROM orders GROUP BY customer_id HAVING COUNT(*) >= 1 "
               "ORDER BY SUM(total) DESC LIMIT 2")
        self.assertEqual(self.rows(sql), [(9,), (1,)])
        for bad in ["SELECT customer_id FROM orders GROUP BY customer_id HAVING total > 1",
                    "SELECT customer_id FROM orders HAVING COUNT(*) > 1",
                    "SELECT * FROM orders WHERE COUNT(*) > 1 HAVING COUNT(*) > 1"]:
            with self.assertRaises(ExecError, msg=bad):
                self.rows(bad)
        with self.assertRaises(ParseError):
            self.rows("SELECT customer_id FROM orders HAVING COUNT(*) > 1 GROUP BY customer_id")


if __name__ == "__main__":
    unittest.main()
