class ShopError(Exception):
    """Base class for shop errors."""


class UnknownSku(ShopError):
    """Raised when a sku has no price."""


class InvalidCoupon(ShopError):
    """Raised when a coupon code is unknown."""
