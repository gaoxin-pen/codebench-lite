Warehouse staff report several inconsistencies with the stock system (`inventory.py`, used through `orders.py`):

- An order that first reserves 6 units of `widget` and later reserves 3 more (stock 10) shows only 3 reserved, so `available("widget")` reports 7 instead of 1 and other orders oversell.
- An order for `[("widget", 2), ("gizmo", 99)]` is rejected because gizmo is short, yet afterwards 2 widgets are still locked up by the rejected order.
- After `ship_order`, the shipped quantities are subtracted from stock but stay counted as reserved, so `available` drops twice. Shipping the same order again removes stock again.

Fix the inventory so that it behaves as documented. `orders.py` is correct and is not part of the fix.
