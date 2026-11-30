import unittest

from bookings import Booking, BookingConflict, Calendar


class CalendarTest(unittest.TestCase):
    def test_ids_increment(self):
        c = Calendar()
        self.assertEqual(c.book(0, 10), 1)
        self.assertEqual(c.book(10, 20), 2)

    def test_touching_is_allowed(self):
        c = Calendar()
        c.book(600, 660)
        c.book(660, 720)
        c.book(540, 600)
        self.assertEqual([(b.start, b.end) for b in c.bookings()], [(540, 600), (600, 660), (660, 720)])

    def test_overlaps_rejected(self):
        c = Calendar()
        c.book(600, 660)
        for s, e in [(630, 640), (590, 601), (659, 700), (500, 800), (600, 660)]:
            with self.subTest(interval=(s, e)):
                with self.assertRaises(BookingConflict):
                    c.book(s, e)
        self.assertEqual(len(c.bookings()), 1)

    def test_invalid_interval(self):
        c = Calendar()
        with self.assertRaises(ValueError):
            c.book(5, 5)
        with self.assertRaises(ValueError):
            c.book(6, 5)

    def test_ids_never_reused(self):
        c = Calendar()
        a = c.book(0, 10, "a")
        b = c.book(10, 20, "b")
        c.cancel(a)
        d = c.book(20, 30, "d")
        self.assertEqual((a, b, d), (1, 2, 3))
        c.cancel(b)
        self.assertEqual([x.label for x in c.bookings()], ["d"])

    def test_cancel_unknown(self):
        c = Calendar()
        with self.assertRaises(KeyError):
            c.cancel(99)

    def test_cancel_frees_time(self):
        c = Calendar()
        i = c.book(0, 10)
        c.cancel(i)
        c.book(5, 8)

    def test_bookings_sorted_and_tuples(self):
        c = Calendar()
        c.book(50, 60, "late")
        c.book(10, 20, "early")
        self.assertEqual(c.bookings()[0], Booking(2, 10, 20, "early"))
        self.assertEqual([b.label for b in c.bookings()], ["early", "late"])

    def test_free_slots_basic(self):
        c = Calendar()
        c.book(600, 660)
        c.book(540, 570)
        self.assertEqual(c.free_slots(480, 720), [(480, 540), (570, 600), (660, 720)])

    def test_free_slots_adjacent_bookings_no_empty_gap(self):
        c = Calendar()
        c.book(10, 20)
        c.book(20, 30)
        self.assertEqual(c.free_slots(0, 40), [(0, 10), (30, 40)])

    def test_free_slots_clipping(self):
        c = Calendar()
        c.book(0, 100)
        c.book(200, 400)
        c.book(500, 600)
        self.assertEqual(c.free_slots(50, 300), [(100, 200)])
        self.assertEqual(c.free_slots(150, 450), [(150, 200), (400, 450)])

    def test_free_slots_empty_and_full(self):
        c = Calendar()
        self.assertEqual(c.free_slots(0, 10), [(0, 10)])
        c.book(0, 10)
        self.assertEqual(c.free_slots(0, 10), [])
        self.assertEqual(c.free_slots(2, 5), [])


if __name__ == "__main__":
    unittest.main()
