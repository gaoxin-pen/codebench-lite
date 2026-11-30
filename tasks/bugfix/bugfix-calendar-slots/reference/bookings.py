"""A single-room booking calendar."""

from collections import namedtuple

Booking = namedtuple("Booking", "id start end label")


class BookingConflict(ValueError):
    """Raised when a new booking overlaps an existing one."""


class Calendar:
    """Bookings are half-open integer intervals [start, end), e.g. minutes.

    * book(start, end, label="") adds a booking and returns its id. Ids are
      1, 2, 3, ... in booking order and are never reused, even after a
      cancellation. Raises ValueError if end <= start and BookingConflict if
      the interval overlaps an existing booking. Intervals that merely touch
      ([10, 20) and [20, 30)) do not overlap.
    * cancel(booking_id) removes a booking; KeyError for unknown ids.
    * bookings() returns the Booking tuples sorted by start.
    * free_slots(day_start, day_end) returns the gaps, as (start, end) tuples
      in increasing order, inside [day_start, day_end) that are not covered by
      any booking. Bookings reaching outside the day are clipped to it, and
      empty gaps are never reported.
    """

    def __init__(self):
        self._items = []
        self._next_id = 1

    def book(self, start, end, label=""):
        if end <= start:
            raise ValueError("end must be after start")
        for item in self._items:
            if start < item.end and item.start < end:
                raise BookingConflict("overlaps booking %d" % item.id)
        booking_id = self._next_id
        self._next_id += 1
        self._items.append(Booking(booking_id, start, end, label))
        return booking_id

    def cancel(self, booking_id):
        for item in self._items:
            if item.id == booking_id:
                self._items.remove(item)
                return
        raise KeyError(booking_id)

    def bookings(self):
        return sorted(self._items, key=lambda b: b.start)

    def free_slots(self, day_start, day_end):
        gaps = []
        cursor = day_start
        for item in self.bookings():
            if item.end <= cursor:
                continue
            if item.start >= day_end:
                break
            if item.start > cursor:
                gaps.append((cursor, item.start))
            cursor = max(cursor, item.end)
        if cursor < day_end:
            gaps.append((cursor, day_end))
        return gaps
