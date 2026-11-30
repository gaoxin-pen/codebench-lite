import unittest
from datetime import date

from recur import monthly_nth_weekday as rule


class RecurrenceTest(unittest.TestCase):
    def test_second_friday(self):
        self.assertEqual(rule(date(2024, 1, 1), 3, 4, 2), [date(2024, 1, 12), date(2024, 2, 9), date(2024, 3, 8)])

    def test_start_after_this_months_hit(self):
        self.assertEqual(rule(date(2024, 1, 13), 3, 4, 2), [date(2024, 2, 9), date(2024, 3, 8), date(2024, 4, 12)])

    def test_start_equal_to_hit_is_included(self):
        self.assertEqual(rule(date(2024, 1, 12), 2, 4, 2), [date(2024, 1, 12), date(2024, 2, 9)])
        self.assertEqual(rule(date(2024, 1, 11), 1, 4, 2), [date(2024, 1, 12)])

    def test_last_weekday(self):
        self.assertEqual(rule(date(2024, 1, 1), 4, 4, -1),
                         [date(2024, 1, 26), date(2024, 2, 23), date(2024, 3, 29), date(2024, 4, 26)])
        self.assertEqual(rule(date(2024, 2, 1), 1, 3, -1), [date(2024, 2, 29)])

    def test_fifth_occurrence_skips_months(self):
        self.assertEqual(rule(date(2024, 1, 1), 4, 4, 5),
                         [date(2024, 3, 29), date(2024, 5, 31), date(2024, 8, 30), date(2024, 11, 29)])

    def test_interval_and_year_rollover(self):
        self.assertEqual(rule(date(2024, 11, 1), 4, 1, 2, interval=3),
                         [date(2024, 11, 12), date(2025, 2, 11), date(2025, 5, 13), date(2025, 8, 12)])
        self.assertEqual(rule(date(2024, 12, 20), 2, 0, 1),
                         [date(2025, 1, 6), date(2025, 2, 3)])

    def test_exclude_does_not_count(self):
        got = rule(date(2024, 1, 1), 3, 4, 2, exclude=[date(2024, 2, 9)])
        self.assertEqual(got, [date(2024, 1, 12), date(2024, 3, 8), date(2024, 4, 12)])
        got = rule(date(2024, 1, 1), 2, 4, 2, exclude=iter([date(2024, 1, 12), date(2023, 5, 5)]))
        self.assertEqual(got, [date(2024, 2, 9), date(2024, 3, 8)])

    def test_leap_day_yearly(self):
        self.assertEqual(rule(date(2024, 2, 1), 2, 3, 5, interval=12), [date(2024, 2, 29), date(2052, 2, 29)])

    def test_yearly_keeps_start_month(self):
        self.assertEqual(rule(date(2023, 7, 20), 3, 6, 1, interval=12),
                         [date(2024, 7, 7), date(2025, 7, 6), date(2026, 7, 5)])

    def test_count_zero(self):
        self.assertEqual(rule(date(2024, 1, 1), 0, 0, 1), [])

    def test_result_types_and_order(self):
        got = rule(date(2023, 12, 31), 30, 2, -1, interval=1)
        self.assertEqual(len(got), 30)
        self.assertTrue(all(type(d) is date and d.weekday() == 2 for d in got))
        self.assertEqual(got, sorted(got))
        self.assertEqual(got[0], date(2024, 1, 31))

    def test_invalid_arguments(self):
        s = date(2024, 1, 1)
        for kwargs in [dict(count=-1, weekday=0, nth=1), dict(count=1, weekday=7, nth=1), dict(count=1, weekday=-1, nth=1),
                       dict(count=1, weekday=0, nth=0), dict(count=1, weekday=0, nth=6), dict(count=1, weekday=0, nth=-2),
                       dict(count=1, weekday=0, nth=1, interval=0)]:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    rule(s, **kwargs)


if __name__ == "__main__":
    unittest.main()
