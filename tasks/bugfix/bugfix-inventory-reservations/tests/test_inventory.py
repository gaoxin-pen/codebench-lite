import unittest

from inventory import Inventory, InsufficientStock
from orders import cancel_order, place_order, ship_order


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.inv = Inventory({"widget": 10, "gizmo": 3})

    def test_available_and_unknown_sku(self):
        self.assertEqual(self.inv.available("widget"), 10)
        self.assertEqual(self.inv.available("nope"), 0)

    def test_reserve_reduces_available(self):
        self.inv.reserve("o1", "widget", 4)
        self.assertEqual(self.inv.available("widget"), 6)
        self.assertEqual(self.inv.reserved("o1"), {"widget": 4})

    def test_reserve_adds_to_existing(self):
        self.inv.reserve("o1", "widget", 6)
        self.inv.reserve("o1", "widget", 3)
        self.assertEqual(self.inv.reserved("o1"), {"widget": 9})
        self.assertEqual(self.inv.available("widget"), 1)

    def test_reserve_over_available_raises_and_changes_nothing(self):
        self.inv.reserve("o1", "widget", 8)
        with self.assertRaises(InsufficientStock) as ctx:
            self.inv.reserve("o2", "widget", 3)
        self.assertEqual(ctx.exception.sku, "widget")
        self.assertEqual(self.inv.reserved("o2"), {})
        self.assertEqual(self.inv.available("widget"), 2)

    def test_invalid_qty(self):
        with self.assertRaises(ValueError):
            self.inv.reserve("o1", "widget", 0)

    def test_reserve_many_atomic(self):
        ok, bad = place_order(self.inv, "o1", [("widget", 2), ("gizmo", 99)])
        self.assertFalse(ok)
        self.assertEqual(bad, "gizmo")
        self.assertEqual(self.inv.available("widget"), 10)
        self.assertEqual(self.inv.reserved("o1"), {})

    def test_reserve_many_failure_keeps_earlier_reservations(self):
        self.inv.reserve("o1", "widget", 2)
        ok, bad = place_order(self.inv, "o1", [("widget", 3), ("gizmo", 99)])
        self.assertFalse(ok)
        self.assertEqual(self.inv.reserved("o1"), {"widget": 2})
        self.assertEqual(self.inv.available("widget"), 8)

    def test_reserve_many_repeated_sku(self):
        ok, bad = place_order(self.inv, "o1", [("gizmo", 2), ("gizmo", 1)])
        self.assertTrue(ok)
        self.assertEqual(self.inv.reserved("o1"), {"gizmo": 3})
        ok, bad = place_order(self.inv, "o2", [("gizmo", 1)])
        self.assertEqual((ok, bad), (False, "gizmo"))

    def test_release(self):
        place_order(self.inv, "o1", [("widget", 5)])
        cancel_order(self.inv, "o1")
        self.assertEqual(self.inv.available("widget"), 10)
        self.assertEqual(self.inv.on_hand("widget"), 10)
        cancel_order(self.inv, "unknown")

    def test_commit_removes_stock_once(self):
        place_order(self.inv, "o1", [("widget", 4), ("gizmo", 1)])
        ship_order(self.inv, "o1")
        self.assertEqual(self.inv.on_hand("widget"), 6)
        self.assertEqual(self.inv.available("widget"), 6)
        self.assertEqual(self.inv.reserved("o1"), {})
        ship_order(self.inv, "o1")
        self.assertEqual(self.inv.on_hand("widget"), 6)
        self.assertEqual(self.inv.on_hand("gizmo"), 2)

    def test_other_orders_unaffected_by_commit(self):
        place_order(self.inv, "o1", [("widget", 4)])
        place_order(self.inv, "o2", [("widget", 3)])
        ship_order(self.inv, "o1")
        self.assertEqual(self.inv.available("widget"), 3)
        self.assertEqual(self.inv.reserved("o2"), {"widget": 3})

    def test_caller_stock_dict_not_modified(self):
        stock = {"a": 5}
        inv = Inventory(stock)
        inv.reserve("o", "a", 5)
        inv.commit("o")
        self.assertEqual(stock, {"a": 5})


if __name__ == "__main__":
    unittest.main()
