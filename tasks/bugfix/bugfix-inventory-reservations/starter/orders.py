"""Order-level operations on top of Inventory (this file is correct)."""

from inventory import InsufficientStock


def place_order(inventory, order_id, lines):
    """Reserve stock for an order. Returns (True, None) on success or
    (False, sku) naming the first SKU that could not be reserved."""
    try:
        inventory.reserve_many(order_id, lines)
    except InsufficientStock as exc:
        return False, exc.sku
    return True, None


def cancel_order(inventory, order_id):
    inventory.release(order_id)


def ship_order(inventory, order_id):
    inventory.commit(order_id)
