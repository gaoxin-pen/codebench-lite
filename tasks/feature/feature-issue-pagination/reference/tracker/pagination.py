import base64
import binascii

from .errors import InvalidCursor


class Page:
    """One page of results plus cursors to its neighbours."""

    def __init__(self, items, next_cursor=None, prev_cursor=None):
        self.items = items
        self.next_cursor = next_cursor
        self.prev_cursor = prev_cursor


def encode_cursor(priority, id):
    raw = ("%d:%d" % (priority, id)).encode("ascii")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def decode_cursor(text):
    if not isinstance(text, str) or not text:
        raise InvalidCursor("bad cursor")
    try:
        raw = base64.urlsafe_b64decode(text.encode("ascii")).decode("ascii")
        left, sep, right = raw.partition(":")
        if not sep:
            raise ValueError
        priority, id = int(left), int(right)
    except (ValueError, binascii.Error, UnicodeError):
        raise InvalidCursor("bad cursor") from None
    if encode_cursor(priority, id) != text:
        raise InvalidCursor("bad cursor")
    return priority, id
