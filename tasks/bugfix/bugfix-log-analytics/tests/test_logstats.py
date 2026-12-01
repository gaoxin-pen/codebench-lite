import unittest
from fractions import Fraction

from logstats.event import Event
from logstats.paginate import paginate
from logstats.parse import parse_lines
from logstats.report import CachedReporter, summarize
from logstats.stats import error_rate_bps, histogram, percentile, top_services
from logstats.stream import batched
from logstats.windows import count_by_window, sliding_counts, window_start


def ev(ts, level="INFO", service="api", seq=0, message="m"):
    return Event(ts, level, service, message, seq)


class ParseTest(unittest.TestCase):
    def test_parse_and_errors(self):
        lines = [
            "100 INFO api started ok\n",
            "oops\n",
            "101 FATAL api bad level\n",
            "x102 WARN db slow query\n",
            "103 ERROR db  disk full",
        ]
        errors = []
        events = list(parse_lines(lines, errors))
        self.assertEqual([(e.ts, e.level, e.service, e.seq) for e in events], [(100, "INFO", "api", 0), (103, "ERROR", "db", 4)])
        self.assertEqual(events[0].message, "started ok")
        self.assertEqual(errors, [1, 2, 3])


class LevelAliasTest(unittest.TestCase):
    def test_case_and_aliases(self):
        lines = ["1 warn a x", "2 Warning a y", "3 err b z", "4 error b w", "5 Info c v", "6 debug c u", "7 fatal c t"]
        errors = []
        events = list(parse_lines(lines, errors))
        self.assertEqual([e.level for e in events], ["WARN", "WARN", "ERROR", "ERROR", "INFO", "DEBUG"])
        self.assertEqual(errors, [6])
        self.assertEqual(events[1].message, "y")

    def test_summary_counts_aliases(self):
        s = summarize(parse_lines(["1 warning a x", "2 ERR a y", "3 err a z"]))
        self.assertEqual(s["by_level"], {"DEBUG": 0, "INFO": 0, "WARN": 1, "ERROR": 2})


class HistogramRateTest(unittest.TestCase):
    def test_histogram(self):
        self.assertEqual(histogram([-1, -10, -11, 0, 5, 9, 10, 25], 10), {-20: 1, -10: 2, 0: 3, 10: 1, 20: 1})
        self.assertEqual(histogram([], 5), {})
        self.assertEqual(histogram([3, 3, 4], 1), {3: 2, 4: 1})
        self.assertEqual(list(histogram([30, -5, 12], 10)), [-10, 10, 30])

    def test_error_rate(self):
        def mk(levels):
            return [ev(i, level=lv, seq=i) for i, lv in enumerate(levels)]
        self.assertEqual(error_rate_bps(mk([])), 0)
        self.assertEqual(error_rate_bps(mk(["ERROR", "INFO"])), 5000)
        self.assertEqual(error_rate_bps(mk(["ERROR", "INFO", "INFO"])), 3333)
        self.assertEqual(error_rate_bps(mk(["ERROR", "ERROR", "INFO"])), 6667)
        self.assertEqual(error_rate_bps(mk(["ERROR"] + ["INFO"] * 15999)), 1)
        self.assertEqual(error_rate_bps(mk(["ERROR"] + ["INFO"] * 31999)), 0)
        self.assertEqual(error_rate_bps(iter(mk(["ERROR", "ERROR"]))), 10000)


class BatchedTest(unittest.TestCase):
    def test_lists_are_independent(self):
        self.assertEqual(list(batched(range(5), 2)), [[0, 1], [2, 3], [4]])
        self.assertEqual(list(batched([], 3)), [])
        self.assertEqual(list(batched("abcd", 4)), [list("abcd")])

    def test_consumer_can_mutate_and_is_lazy(self):
        out = []
        for chunk in batched(iter(range(6)), 3):
            chunk.append("x")
            out.append(chunk)
        self.assertEqual(out, [[0, 1, 2, "x"], [3, 4, 5, "x"]])
        gen = batched((i for i in range(10 ** 9)), 2)
        self.assertEqual(next(gen), [0, 1])

    def test_bad_size(self):
        with self.assertRaises(ValueError):
            list(batched([1], 0))


class WindowTest(unittest.TestCase):
    def test_window_start_with_origin(self):
        self.assertEqual(window_start(70, 60, origin=15), 15)
        self.assertEqual(window_start(75, 60, origin=15), 75)
        self.assertEqual(window_start(14, 60, origin=15), -45)
        self.assertEqual(window_start(15, 60, origin=15), 15)
        self.assertEqual(window_start(-1, 60), -60)
        self.assertEqual(window_start(119, 60), 60)
        self.assertEqual(window_start(130, 30, origin=-7), 113)

    def test_window_start_properties(self):
        for size in (1, 7, 60):
            for origin in (-20, 0, 13):
                for ts in range(-100, 100, 9):
                    s = window_start(ts, size, origin)
                    self.assertLessEqual(s, ts)
                    self.assertLess(ts, s + size)
                    self.assertEqual((s - origin) % size, 0)

    def test_count_by_window_zero_fill(self):
        events = [ev(5), ev(10), ev(130), ev(131)]
        self.assertEqual(count_by_window(events, 60), {0: 2, 60: 0, 120: 2})
        self.assertEqual(count_by_window([], 60), {})

    def test_count_by_window_with_origin(self):
        events = [ev(14), ev(15), ev(70), ev(75)]
        self.assertEqual(count_by_window(events, 60, origin=15), {-45: 1, 15: 2, 75: 1})


class SlidingTest(unittest.TestCase):
    def test_basic(self):
        events = [ev(0), ev(30, seq=1), ev(60, seq=2), ev(100, seq=3)]
        self.assertEqual(sliding_counts(events, 60, 30), [(0, 2), (30, 2), (60, 2), (90, 1)])

    def test_end_is_exclusive(self):
        events = [ev(0), ev(60, seq=1)]
        self.assertEqual(sliding_counts(events, 60, 60), [(0, 1), (60, 1)])

    def test_last_event_window_included_and_origin(self):
        self.assertEqual(sliding_counts([ev(5)], 10, 5), [(5, 1)])
        self.assertEqual(sliding_counts([ev(7), ev(8, seq=1)], 10, 5, origin=2), [(7, 2)])
        self.assertEqual(sliding_counts([ev(3), ev(12, seq=1)], 10, 5, origin=2), [(2, 1), (7, 1), (12, 1)])
        self.assertEqual(sliding_counts([], 10, 5), [])


class StatsTest(unittest.TestCase):
    def test_percentile_examples(self):
        self.assertEqual(percentile([1, 2, 3, 4], 50), 2)
        self.assertEqual(percentile(list(range(1, 11)), 90), 9)
        self.assertEqual(percentile(list(range(1, 11)), 70), 7)
        self.assertEqual(percentile(list(range(1, 11)), 100), 10)
        self.assertEqual(percentile(list(range(1, 11)), 0), 1)
        self.assertEqual(percentile([5, 1, 3], 1), 1)
        self.assertEqual(percentile([42], 99), 42)
        self.assertIsNone(percentile([], 50))
        with self.assertRaises(ValueError):
            percentile([1], 101)

    def test_percentile_matches_exact_rank(self):
        for n in (1, 2, 3, 7, 10, 20, 100, 1000):
            values = [(i * 37) % 1009 for i in range(n)]
            ordered = sorted(values)
            for p in range(0, 101):
                rank = max(1, -(-(p * n) // 100))
                self.assertEqual(percentile(values, p), ordered[rank - 1], (n, p))

    def test_top_services_tie_break(self):
        events = [ev(1, service=s) for s in ["web", "db", "web", "api", "db", "cache", "api"]]
        self.assertEqual(top_services(events, 3), [("api", 2), ("db", 2), ("web", 2)])
        self.assertEqual(top_services(events, 10)[-1], ("cache", 1))
        self.assertEqual(top_services([], 3), [])
        self.assertEqual(top_services(events, 1), [("api", 2)])


class PaginateTest(unittest.TestCase):
    def collect(self, events, limit):
        pages, cursor = [], None
        while True:
            page, cursor = paginate(events, limit, cursor)
            pages.append([e.seq for e in page])
            if cursor is None:
                return pages

    def test_ties_across_page_boundary(self):
        events = [ev(10, seq=0), ev(10, seq=1), ev(10, seq=2), ev(10, seq=3), ev(11, seq=4)]
        self.assertEqual(self.collect(events, 2), [[0, 1], [2, 3], [4]])

    def test_exact_multiple_has_no_empty_page(self):
        events = [ev(i, seq=i) for i in range(6)]
        self.assertEqual(self.collect(events, 3), [[0, 1, 2], [3, 4, 5]])
        page, cursor = paginate(events, 6)
        self.assertEqual(len(page), 6)
        self.assertIsNone(cursor)

    def test_unsorted_input_and_distinct_timestamps(self):
        events = [ev(30, seq=2), ev(10, seq=0), ev(20, seq=1)]
        self.assertEqual(self.collect(events, 1), [[0], [1], [2]])
        page, cursor = paginate(events, 2)
        self.assertEqual(cursor, (20, 1))

    def test_empty_and_bad_limit(self):
        self.assertEqual(paginate([], 5), ([], None))
        with self.assertRaises(ValueError):
            paginate([], 0)

    def test_same_timestamp_ordered_by_seq(self):
        events = [ev(5, seq=3), ev(5, seq=1), ev(5, seq=2)]
        page, cursor = paginate(events, 2)
        self.assertEqual([e.seq for e in page], [1, 2])
        self.assertEqual(cursor, (5, 2))
        page, cursor = paginate(events, 2, cursor)
        self.assertEqual([e.seq for e in page], [3])
        self.assertIsNone(cursor)


LINES = [
    "0 INFO api a",
    "10 ERROR db b",
    "20 WARN api c",
    "20 ERROR web d",
    "130 INFO db e",
    "bad line",
    "140 DEBUG api f",
]


class ReportTest(unittest.TestCase):
    def test_summary_of_list(self):
        s = summarize(list(parse_lines(LINES)))
        self.assertEqual(s["total"], 6)
        self.assertEqual(s["by_level"], {"DEBUG": 1, "INFO": 2, "WARN": 1, "ERROR": 2})
        self.assertEqual(s["top_services"], [("api", 3), ("db", 2), ("web", 1)])
        self.assertEqual(s["windows"], {0: 4, 60: 0, 120: 2})
        self.assertEqual(s["median_gap"], 10)

    def test_summary_of_generator_equals_list(self):
        self.assertEqual(summarize(parse_lines(LINES)), summarize(list(parse_lines(LINES))))

    def test_filters(self):
        s = summarize(parse_lines(LINES), min_level="WARN")
        self.assertEqual(s["total"], 3)
        self.assertEqual(s["top_services"], [("api", 1), ("db", 1), ("web", 1)])
        s = summarize(parse_lines(LINES), since=10, until=130)
        self.assertEqual(s["total"], 3)
        self.assertEqual(s["windows"], {0: 3})
        self.assertEqual(s["median_gap"], 0)

    def test_until_is_exclusive_and_since_inclusive(self):
        events = [ev(10, seq=0), ev(20, seq=1), ev(30, seq=2)]
        self.assertEqual(summarize(events, since=10, until=30)["total"], 2)
        self.assertEqual(summarize(events, since=11, until=31)["total"], 2)
        self.assertEqual(summarize(events, until=10)["total"], 0)

    def test_median_gap_edge_cases(self):
        self.assertIsNone(summarize(iter([]))["median_gap"])
        self.assertIsNone(summarize(iter([ev(1)]))["median_gap"])
        self.assertEqual(summarize(iter([ev(1), ev(4)]))["median_gap"], 3)


class CacheTest(unittest.TestCase):
    def test_levels_do_not_share_cache(self):
        rep = CachedReporter(parse_lines(LINES))
        everything = rep.summary()
        errors = rep.summary(min_level="ERROR")
        self.assertEqual(everything["total"], 6)
        self.assertEqual(errors["total"], 2)
        self.assertEqual(rep.summary()["total"], 6)
        self.assertEqual(rep.summary(min_level="ERROR", since=15)["total"], 1)

    def test_add_invalidates_and_copies(self):
        rep = CachedReporter([ev(1), ev(2, seq=1)])
        first = rep.summary()
        first["total"] = 99
        self.assertEqual(rep.summary()["total"], 2)
        rep.add(ev(3, seq=2))
        self.assertEqual(rep.summary()["total"], 3)

    def test_window_in_key(self):
        rep = CachedReporter([ev(1), ev(100, seq=1)])
        self.assertEqual(rep.summary(window=60)["windows"], {0: 1, 60: 1})
        self.assertEqual(rep.summary(window=200)["windows"], {0: 2})


if __name__ == "__main__":
    unittest.main()
