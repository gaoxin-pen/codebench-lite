import unittest

from tracker import InvalidCursor, IssueStore


def build():
    s = IssueStore()
    for i, pr in enumerate([1, 5, 3, 5, 1, 3, 2], start=1):
        s.add("t%d" % i, priority=pr)
    return s  # order by (-prio, id): 2,4,3,6,7,1,5


def ids(page):
    return [i.id for i in page.items]


class LegacyTest(unittest.TestCase):
    def test_list_order_and_status(self):
        s = build()
        s.set_status(4, "closed")
        self.assertEqual([i.id for i in s.list()], [2, 4, 3, 6, 7, 1, 5])
        self.assertEqual([i.id for i in s.list("closed")], [4])
        s.delete(2)
        s.set_priority(5, 9)
        self.assertEqual([i.id for i in s.list()], [5, 4, 3, 6, 7, 1])


class PageTest(unittest.TestCase):
    def test_forward_walk(self):
        s = build()
        p1 = s.page(3)
        self.assertEqual(ids(p1), [2, 4, 3])
        self.assertIsNone(p1.prev_cursor)
        self.assertIsNotNone(p1.next_cursor)
        p2 = s.page(3, cursor=p1.next_cursor)
        self.assertEqual(ids(p2), [6, 7, 1])
        self.assertIsNotNone(p2.prev_cursor)
        p3 = s.page(3, cursor=p2.next_cursor)
        self.assertEqual(ids(p3), [5])
        self.assertIsNone(p3.next_cursor)
        self.assertIsNotNone(p3.prev_cursor)

    def test_exact_fit_has_no_next(self):
        s = build()
        p = s.page(7)
        self.assertEqual(len(p.items), 7)
        self.assertEqual((p.next_cursor, p.prev_cursor), (None, None))
        self.assertEqual(s.page(100).items, p.items)

    def test_backward_from_cursor(self):
        s = build()
        p = s.page(3, cursor=s.page(5).next_cursor)  # after item 7 -> 1, 5
        self.assertEqual(ids(p), [1, 5])
        back = s.page(2, cursor=p.prev_cursor, direction="backward")
        self.assertEqual(ids(back), [6, 7])
        self.assertIsNotNone(back.next_cursor)
        back2 = s.page(2, cursor=back.prev_cursor, direction="backward")
        self.assertEqual(ids(back2), [4, 3])
        back3 = s.page(2, cursor=back2.prev_cursor, direction="backward")
        self.assertEqual(ids(back3), [2])
        self.assertIsNone(back3.prev_cursor)
        self.assertIsNotNone(back3.next_cursor)

    def test_backward_without_cursor_is_last_page(self):
        s = build()
        p = s.page(3, direction="backward")
        self.assertEqual(ids(p), [7, 1, 5])
        self.assertIsNone(p.next_cursor)
        self.assertIsNotNone(p.prev_cursor)
        self.assertEqual(ids(s.page(50, direction="backward")), [2, 4, 3, 6, 7, 1, 5])

    def test_cursor_survives_changes(self):
        s = build()
        p1 = s.page(2)  # 2, 4
        s.delete(4)  # the cursor's own issue disappears
        s.add("new-high", priority=9)  # sorts before everything; must not reappear
        s.set_priority(1, 4)  # moves ahead of the cursor? (-4, 1) > (-5, 4): after the cursor
        p2 = s.page(10, cursor=p1.next_cursor)
        self.assertEqual(ids(p2), [1, 3, 6, 7, 5])

    def test_cursor_when_item_moves_back_before(self):
        s = build()
        p1 = s.page(2)  # ends at issue 4 (prio 5)
        s.set_priority(3, 10)  # jumps ahead of cursor position
        p2 = s.page(10, cursor=p1.next_cursor)
        self.assertEqual(ids(p2), [6, 7, 1, 5])
        back = s.page(10, cursor=p2.prev_cursor, direction="backward")
        self.assertEqual(ids(back), [3, 2, 4])

    def test_status_filter(self):
        s = build()
        for i in (2, 3, 7):
            s.set_status(i, "closed")
        p = s.page(2, status="open")
        self.assertEqual(ids(p), [4, 6])
        self.assertIsNotNone(p.next_cursor)
        p = s.page(2, cursor=p.next_cursor, status="open")
        self.assertEqual(ids(p), [1, 5])
        self.assertIsNone(p.next_cursor)
        closed = s.page(5, status="closed")
        self.assertEqual(ids(closed), [2, 3, 7])
        self.assertEqual((closed.next_cursor, closed.prev_cursor), (None, None))
        self.assertEqual(s.page(5, status="nothing").items, [])

    def test_empty_results_have_no_cursors(self):
        s = IssueStore()
        p = s.page(5)
        self.assertEqual((p.items, p.next_cursor, p.prev_cursor), ([], None, None))
        s = build()
        from tracker.pagination import encode_cursor

        past = s.page(3, cursor=encode_cursor(-99, 1))
        self.assertEqual((past.items, past.next_cursor, past.prev_cursor), ([], None, None))
        everything = s.page(3, cursor=encode_cursor(-99, 1), direction="backward")
        self.assertEqual(ids(everything), [7, 1, 5])
        before = s.page(3, cursor=encode_cursor(99, 1), direction="backward")
        self.assertEqual(before.items, [])

    def test_validation(self):
        s = build()
        for bad in (0, 101, -1, 1.5, True, "3", None):
            with self.assertRaises(ValueError):
                s.page(bad)
        with self.assertRaises(ValueError):
            s.page(2, direction="sideways")

    def test_invalid_cursor(self):
        s = build()
        for bad in ("", "garbage!", "bm90LWEtY3Vyc29y", 5, b"abc", ["x"], "MToy="):
            with self.assertRaises(InvalidCursor):
                s.page(2, cursor=bad)
        self.assertTrue(issubclass(InvalidCursor, ValueError))

    def test_cursor_roundtrip_helpers(self):
        from tracker.pagination import decode_cursor, encode_cursor

        for pr, id in ((0, 1), (-3, 7), (12, 400)):
            c = encode_cursor(pr, id)
            self.assertIsInstance(c, str)
            self.assertEqual(decode_cursor(c), (pr, id))


if __name__ == "__main__":
    unittest.main()
