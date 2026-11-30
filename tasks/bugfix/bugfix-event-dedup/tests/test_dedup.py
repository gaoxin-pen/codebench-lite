import copy
import unittest

from dedup import dedupe_events


def ev(i, ts, tag=""):
    return {"id": i, "ts": ts, "tag": tag}


class DedupTest(unittest.TestCase):
    def test_no_duplicates(self):
        events = [ev("a", 1), ev("b", 2)]
        self.assertEqual(dedupe_events(events, 10), events)

    def test_simple_duplicate(self):
        out = dedupe_events([ev("a", 1, "x"), ev("a", 3, "y")], 10)
        self.assertEqual([e["tag"] for e in out], ["x"])

    def test_boundary_inclusive(self):
        out = dedupe_events([ev("a", 0), ev("a", 10)], 10)
        self.assertEqual([e["ts"] for e in out], [0])
        out = dedupe_events([ev("a", 0), ev("a", 11)], 10)
        self.assertEqual([e["ts"] for e in out], [0, 11])

    def test_window_not_extended_by_dropped(self):
        events = [ev("a", t) for t in (0, 8, 16, 24)]
        out = dedupe_events(events, 10)
        self.assertEqual([e["ts"] for e in out], [0, 16])

    def test_sorted_by_ts(self):
        events = [ev("c", 5), ev("a", 1), ev("b", 3)]
        out = dedupe_events(events, 0)
        self.assertEqual([e["id"] for e in out], ["a", "b", "c"])

    def test_out_of_order_duplicate(self):
        events = [ev("a", 9, "late"), ev("a", 2, "early")]
        out = dedupe_events(events, 10)
        self.assertEqual([e["tag"] for e in out], ["early"])

    def test_equal_ts_keeps_input_order(self):
        events = [ev("b", 5), ev("a", 5), ev("c", 5)]
        out = dedupe_events(events, 3)
        self.assertEqual([e["id"] for e in out], ["b", "a", "c"])

    def test_same_id_same_ts_first_wins(self):
        out = dedupe_events([ev("a", 5, "first"), ev("a", 5, "second")], 0)
        self.assertEqual([e["tag"] for e in out], ["first"])

    def test_zero_ts_not_special(self):
        out = dedupe_events([ev("a", 0, "x"), ev("a", 1, "y")], 5)
        self.assertEqual([e["tag"] for e in out], ["x"])

    def test_input_not_modified(self):
        events = [ev("c", 9), ev("a", 1), ev("a", 2)]
        snapshot = copy.deepcopy(events)
        out = dedupe_events(events, 5)
        self.assertEqual(events, snapshot)
        self.assertIsNot(out, events)


if __name__ == "__main__":
    unittest.main()
