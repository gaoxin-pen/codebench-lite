import random
import unittest
from datetime import datetime

from cronnext import next_fire

D = datetime


class SyntaxTest(unittest.TestCase):
    def test_simple_fields(self):
        a = D(2024, 3, 10, 12, 0, 0)
        self.assertEqual(next_fire("* * * * *", a), D(2024, 3, 10, 12, 1))
        self.assertEqual(next_fire("30 14 * * *", a), D(2024, 3, 10, 14, 30))
        self.assertEqual(next_fire("0 12 * * *", a), D(2024, 3, 11, 12, 0))
        self.assertEqual(next_fire("0 0 1 * *", a), D(2024, 4, 1, 0, 0))
        self.assertEqual(next_fire("15 3 5 6 *", a), D(2024, 6, 5, 3, 15))

    def test_strictly_after_and_seconds(self):
        self.assertEqual(next_fire("0 10 * * *", D(2024, 1, 1, 10, 0, 0)), D(2024, 1, 2, 10, 0))
        self.assertEqual(next_fire("0 10 * * *", D(2024, 1, 1, 9, 59, 59, 999999)), D(2024, 1, 1, 10, 0))
        self.assertEqual(next_fire("0 10 * * *", D(2024, 1, 1, 10, 0, 30)), D(2024, 1, 2, 10, 0))
        self.assertEqual(next_fire("* * * * *", D(2024, 12, 31, 23, 59, 59)), D(2025, 1, 1, 0, 0))
        r = next_fire("*/20 * * * *", D(2024, 5, 5, 5, 5, 5, 5))
        self.assertEqual((r.second, r.microsecond), (0, 0))
        self.assertEqual(r, D(2024, 5, 5, 5, 20))

    def test_lists_ranges_steps(self):
        a = D(2024, 3, 10, 12, 7)
        self.assertEqual(next_fire("*/15 * * * *", a), D(2024, 3, 10, 12, 15))
        self.assertEqual(next_fire("5,50 12 * * *", a), D(2024, 3, 10, 12, 50))
        self.assertEqual(next_fire("10-20/4 12 * * *", a), D(2024, 3, 10, 12, 10))
        self.assertEqual(next_fire("10-20/4 12 * * *", D(2024, 3, 10, 12, 10)), D(2024, 3, 10, 12, 14))
        self.assertEqual(next_fire("10-20/4 12 * * *", D(2024, 3, 10, 12, 18)), D(2024, 3, 11, 12, 10))
        self.assertEqual(next_fire("*/100 * * * *", D(2024, 3, 10, 12, 0)), D(2024, 3, 10, 13, 0))
        self.assertEqual(next_fire("0 0 */10 * *", D(2024, 1, 1)), D(2024, 1, 11))
        self.assertEqual(next_fire("0 0 */10 * *", D(2024, 1, 31)), D(2024, 2, 1))
        self.assertEqual(next_fire("0 0 1 */5 *", D(2024, 1, 1)), D(2024, 6, 1))
        self.assertEqual(next_fire("0,0,30 0-2,22 * * *", D(2024, 1, 1, 2, 30)), D(2024, 1, 1, 22, 0))
        self.assertEqual(next_fire("  0\t0   1 1 *  ", D(2024, 1, 1)), D(2025, 1, 1))

    def test_invalid(self):
        bad = ["", "* * * *", "* * * * * *", "60 * * * *", "* 24 * * *", "* * 0 * *", "* * 32 * *", "* * * 0 *",
               "* * * 13 *", "* * * * 7", "1,,2 * * * *", ",1 * * * *", "1, * * * *", "5/10 * * * *", "*/0 * * * *",
               "*/ * * * *", "*/-1 * * * *", "-5 * * * *", "+5 * * * *", "1.5 * * * *",
               "a * * * *", "* * * * MON-", "* * * x *", "1-2-3 * * * *", "*-5 * * * *", "1-60 * * * *",
               "*/2/3 * * * *", "1 - 5 * * * *", "? * * * *", "*/1x * * * *", "1/2-5 * * * *"]
        for e in bad:
            with self.assertRaises(ValueError, msg=repr(e)):
                next_fire(e, D(2024, 1, 1))
        with self.assertRaises(ValueError):
            next_fire("99 * * * *", D(9999, 12, 31, 23, 59))
        for e in ["007 00 01 01 00", "0-59/59 0-23 1-31 1-12 0-6", "*/59 */23 */31 */12 */6", "5-5 * * * *"]:
            next_fire(e, D(2024, 1, 1))  # valid

    def test_leading_zero_and_equal_range(self):
        self.assertEqual(next_fire("05 03 02 01 *", D(2024, 1, 1)), D(2024, 1, 2, 3, 5))
        self.assertEqual(next_fire("5-5 * * * *", D(2024, 1, 1, 0, 5)), D(2024, 1, 1, 1, 5))


class DayRulesTest(unittest.TestCase):
    def test_dow_only(self):
        # 2024-03-10 is a Sunday
        self.assertEqual(next_fire("0 9 * * 1", D(2024, 3, 10, 12)), D(2024, 3, 11, 9))
        self.assertEqual(next_fire("0 9 * * 0", D(2024, 3, 10, 12)), D(2024, 3, 17, 9))
        self.assertEqual(next_fire("0 9 * * 0", D(2024, 3, 10, 8)), D(2024, 3, 10, 9))
        self.assertEqual(next_fire("0 9 * * 6", D(2024, 3, 10, 12)), D(2024, 3, 16, 9))
        self.assertEqual(next_fire("0 9 * * 1-5", D(2024, 3, 15, 9)), D(2024, 3, 18, 9))
        self.assertEqual(next_fire("0 9 * * 6,0", D(2024, 3, 15, 9)), D(2024, 3, 16, 9))

    def test_or_semantics_when_both_restricted(self):
        # 15th of month OR Monday
        self.assertEqual(next_fire("0 0 15 * 1", D(2024, 3, 10)), D(2024, 3, 11))
        self.assertEqual(next_fire("0 0 15 * 1", D(2024, 3, 11)), D(2024, 3, 15))
        self.assertEqual(next_fire("0 0 15 * 1", D(2024, 3, 15)), D(2024, 3, 18))
        # 13th OR Friday
        self.assertEqual(next_fire("0 0 13 * 5", D(2024, 9, 14)), D(2024, 9, 20))
        self.assertEqual(next_fire("0 0 13 * 5", D(2024, 9, 28)), D(2024, 10, 4))
        self.assertEqual(next_fire("0 0 13 * 5", D(2024, 10, 4)), D(2024, 10, 11))
        self.assertEqual(next_fire("0 0 13 * 5", D(2024, 10, 11)), D(2024, 10, 13))

    def test_and_semantics_with_star(self):
        # dow is `*`: only the day-of-month restricts
        self.assertEqual(next_fire("0 0 13 * *", D(2024, 9, 14)), D(2024, 10, 13))
        # star-prefixed fields are unrestricted, so AND applies
        # odd days (1,3,5..) AND Monday: March 2024 Mondays are 4, 11, 18, 25 -> 11, 25 are odd
        self.assertEqual(next_fire("0 0 */2 * 1", D(2024, 3, 10)), D(2024, 3, 11))
        self.assertEqual(next_fire("0 0 */2 * 1", D(2024, 3, 11)), D(2024, 3, 25))
        # `*,5` also counts as unrestricted
        self.assertEqual(next_fire("0 0 *,5 * 1", D(2024, 3, 11)), D(2024, 3, 18))
        self.assertEqual(next_fire("0 0 10 * *,3", D(2024, 3, 11)), D(2024, 4, 10))
        # `5,*` is restricted: OR with Monday
        self.assertEqual(next_fire("0 0 5,* * 1", D(2024, 3, 11)), D(2024, 3, 12))

    def test_month_and_day_limits(self):
        self.assertEqual(next_fire("0 0 31 * *", D(2024, 4, 1)), D(2024, 5, 31))
        self.assertEqual(next_fire("0 0 31 * *", D(2024, 5, 31)), D(2024, 7, 31))
        self.assertEqual(next_fire("0 0 30 * *", D(2024, 1, 30)), D(2024, 3, 30))
        self.assertEqual(next_fire("0 0 29 2 *", D(2023, 3, 1)), D(2024, 2, 29))
        self.assertEqual(next_fire("0 0 29 2 *", D(2024, 2, 29)), D(2028, 2, 29))
        self.assertEqual(next_fire("0 0 29 2 *", D(2096, 3, 1)), D(2104, 2, 29))
        self.assertEqual(next_fire("0 0 29 2 *", D(1896, 3, 1)), D(1904, 2, 29))
        self.assertEqual(next_fire("0 0 29 2 *", D(2097, 1, 1)), D(2104, 2, 29))
        self.assertIsNone(next_fire("0 0 30 2 *", D(2024, 1, 1)))
        self.assertIsNone(next_fire("0 0 31 4,6,9,11 *", D(2024, 1, 1)))
        # 31 OR Monday in a 30-day month is still matched by Mondays
        self.assertEqual(next_fire("0 0 31 4 1", D(2024, 4, 1)), D(2024, 4, 8))

    def test_horizon(self):
        self.assertEqual(next_fire("0 0 29 2 *", D(2096, 2, 29, 0, 0)), D(2104, 2, 29))
        self.assertEqual(next_fire("0 0 29 2 *", D(2096, 2, 29, 0, 1)), D(2104, 2, 29))

    def test_year_end_and_max(self):
        self.assertIsNone(next_fire("0 0 1 1 *", D(9999, 1, 1)))
        self.assertEqual(next_fire("59 23 31 12 *", D(9998, 12, 31, 23, 59)), D(9999, 12, 31, 23, 59))
        self.assertIsNone(next_fire("59 23 31 12 *", D(9999, 12, 31, 23, 59)))
        self.assertEqual(next_fire("0 0 * * *", D(9999, 12, 30, 12)), D(9999, 12, 31))
        self.assertIsNone(next_fire("0 0 * * *", D(9999, 12, 31, 0, 0)))
        self.assertEqual(next_fire("0 0 29 2 *", D(2096, 3, 1)).year, 2104)

    def test_horizon_none_for_weekday_feb29(self):
        # `*/6` is unrestricted and means Sunday or Saturday, combined by AND with Feb 29: 2020 (Sat), 2032 (Sun), 2048 (Sat)
        self.assertEqual(next_fire("0 0 29 2 */6", D(2019, 1, 1)), D(2020, 2, 29))
        self.assertIsNone(next_fire("0 0 29 2 */6", D(2020, 3, 1)))  # 2032 is more than 8 years away
        self.assertEqual(next_fire("0 0 29 2 */6", D(2040, 1, 1)), D(2048, 2, 29))
        self.assertIsNone(next_fire("0 0 29 2 */6", D(2039, 12, 31)))


class ExtendedSyntaxTest(unittest.TestCase):
    def test_names(self):
        self.assertEqual(next_fire("0 0 1 jan *", D(2024, 3, 10)), D(2025, 1, 1))
        self.assertEqual(next_fire("0 0 1 MAR-may *", D(2024, 3, 10)), D(2024, 4, 1))
        self.assertEqual(next_fire("0 9 * * mon", D(2024, 3, 10)), D(2024, 3, 11, 9))
        self.assertEqual(next_fire("0 9 * * SAT,Sun", D(2024, 3, 12)), D(2024, 3, 16, 9))
        self.assertEqual(next_fire("0 9 * * MON-FRI/2", D(2024, 3, 11, 10)), D(2024, 3, 13, 9))
        self.assertEqual(next_fire("0 9 * * MON-FRI/2", D(2024, 3, 15, 10)), D(2024, 3, 18, 9))
        self.assertEqual(next_fire("0 0 1 JUN-AUG/2 *", D(2024, 6, 1)), D(2024, 8, 1))

    def test_wraparound_ranges(self):
        self.assertEqual(next_fire("0 22-2 * * *", D(2024, 3, 10, 3, 0)), D(2024, 3, 10, 22, 0))
        self.assertEqual(next_fire("0 22-2 * * *", D(2024, 3, 10, 23, 30)), D(2024, 3, 11, 0, 0))
        self.assertEqual(next_fire("0 22-2 * * *", D(2024, 3, 10, 1, 30)), D(2024, 3, 10, 2, 0))
        self.assertEqual(next_fire("0 22-2/2 * * *", D(2024, 3, 10, 22, 0)), D(2024, 3, 11, 0, 0))
        self.assertEqual(next_fire("0 22-2/2 * * *", D(2024, 3, 11, 0, 0)), D(2024, 3, 11, 2, 0))
        self.assertEqual(next_fire("0 22-2/2 * * *", D(2024, 3, 11, 2, 0)), D(2024, 3, 11, 22, 0))
        self.assertEqual(next_fire("0 22-2/3 * * *", D(2024, 3, 11, 2, 0)), D(2024, 3, 11, 22, 0))
        self.assertEqual(next_fire("0 22-2/3 * * *", D(2024, 3, 11, 22, 0)), D(2024, 3, 12, 1, 0))
        self.assertEqual(next_fire("50-10/5 3 * * *", D(2024, 3, 10, 3, 10)), D(2024, 3, 10, 3, 50))
        self.assertEqual(next_fire("50-10/5 3 * * *", D(2024, 3, 10, 3, 55)), D(2024, 3, 11, 3, 0))
        self.assertEqual(next_fire("0 0 28-3 * *", D(2024, 3, 3)), D(2024, 3, 28))
        self.assertEqual(next_fire("0 0 28-3 * *", D(2024, 3, 31)), D(2024, 4, 1))
        self.assertEqual(next_fire("0 0 1 NOV-FEB *", D(2024, 3, 10)), D(2024, 11, 1))
        self.assertEqual(next_fire("0 0 1 NOV-FEB *", D(2024, 1, 1)), D(2024, 2, 1))
        self.assertEqual(next_fire("0 0 * * FRI-MON", D(2024, 3, 12)), D(2024, 3, 15))
        self.assertEqual(next_fire("0 0 * * FRI-MON", D(2024, 3, 17)), D(2024, 3, 18))
        self.assertEqual(next_fire("0 0 * * FRI-MON", D(2024, 3, 18)), D(2024, 3, 22))
        self.assertEqual(next_fire("0 0 * * 6-0", D(2024, 3, 10)), D(2024, 3, 16))

    def test_last_day_of_month(self):
        self.assertEqual(next_fire("0 0 L * *", D(2024, 2, 1)), D(2024, 2, 29))
        self.assertEqual(next_fire("0 0 L * *", D(2023, 2, 1)), D(2023, 2, 28))
        self.assertEqual(next_fire("0 0 L * *", D(2024, 2, 29)), D(2024, 3, 31))
        self.assertEqual(next_fire("0 0 L * *", D(2024, 4, 1)), D(2024, 4, 30))
        self.assertEqual(next_fire("0 0 L 2 *", D(2024, 3, 1)), D(2025, 2, 28))
        self.assertEqual(next_fire("0 0 L 2 *", D(2099, 3, 1)), D(2100, 2, 28))
        self.assertEqual(next_fire("0 0 10,L * *", D(2024, 4, 11)), D(2024, 4, 30))
        self.assertEqual(next_fire("0 0 L,10 * *", D(2024, 4, 30)), D(2024, 5, 10))

    def test_nth_and_last_weekday(self):
        # March 2024: Fridays are 1, 8, 15, 22, 29; Mondays 4, 11, 18, 25
        self.assertEqual(next_fire("0 0 * * FRI#2", D(2024, 3, 1)), D(2024, 3, 8))
        self.assertEqual(next_fire("0 0 * * 5#1", D(2024, 2, 28)), D(2024, 3, 1))
        self.assertEqual(next_fire("0 0 * * 5#5", D(2024, 3, 1)), D(2024, 3, 29))
        self.assertEqual(next_fire("0 0 * * 5#5", D(2024, 3, 29)), D(2024, 5, 31))
        self.assertEqual(next_fire("0 0 * * MON#1,MON#3", D(2024, 3, 5)), D(2024, 3, 18))
        self.assertEqual(next_fire("0 0 * * 5L", D(2024, 2, 1)), D(2024, 2, 23))
        self.assertEqual(next_fire("0 0 * * FRIL", D(2024, 3, 1)), D(2024, 3, 29))
        self.assertEqual(next_fire("0 0 * * 0L", D(2024, 3, 1)), D(2024, 3, 31))
        self.assertEqual(next_fire("0 0 * * 1L", D(2024, 3, 1)), D(2024, 3, 25))
        self.assertEqual(next_fire("0 0 * * 4L", D(2024, 2, 1)), D(2024, 2, 29))
        self.assertEqual(next_fire("0 0 * * 4L", D(2024, 2, 29)), D(2024, 3, 28))
        self.assertEqual(next_fire("0 0 * * 1#2,5L", D(2024, 3, 11)), D(2024, 3, 29))
        self.assertEqual(next_fire("0 0 * * 1#2,5L", D(2024, 3, 10)), D(2024, 3, 11))
        self.assertEqual(next_fire("0 0 * * 6#1", D(2024, 3, 1)), D(2024, 3, 2))
        self.assertEqual(next_fire("0 0 * * 3,5#2", D(2024, 3, 7)), D(2024, 3, 8))

    def test_special_items_and_dom_dow_rule(self):
        # `L` and `#` fields are restricted (they do not start with `*`), so OR applies
        self.assertEqual(next_fire("0 0 L * MON", D(2024, 3, 11)), D(2024, 3, 18))
        self.assertEqual(next_fire("0 0 L * MON", D(2024, 3, 25)), D(2024, 3, 31))
        self.assertEqual(next_fire("0 0 1 * FRI#2", D(2024, 3, 2)), D(2024, 3, 8))
        self.assertEqual(next_fire("0 0 1 * FRI#2", D(2024, 3, 8)), D(2024, 4, 1))
        self.assertEqual(next_fire("0 0 * * FRIL", D(2024, 3, 29)), D(2024, 4, 26))
        # `*` in the other field switches to AND
        self.assertEqual(next_fire("0 0 */1 * FRIL", D(2024, 3, 29)), D(2024, 4, 26))
        self.assertEqual(next_fire("0 0 L * */1", D(2024, 3, 31)), D(2024, 4, 30))

    def test_invalid_extended(self):
        bad = ["0 0 L-3 * *", "0 0 L/2 * *", "0 0 l * *", "0 0 * * L", "0 0 * * 5l", "0 0 * * 5#0", "0 0 * * 5#6",
               "0 0 * * 5#", "0 0 * * #2", "0 0 * * 5L/2", "0 0 * * 5#2/2", "0 0 * * 5#12", "0 0 5#2 * *", "0 0 5L * *",
               "0 0 * * 7L", "0 0 * * 7#1", "0 0 * * MON-5#2", "0 0 * * FOO", "0 0 * FOO *", "0 0 * * JAN", "0 0 * MON *",
               "JAN 0 * * *", "0 MON * * *", "0 0 * * L5", "0 0 * * 5L,", "0 0 * * *#2", "0 0 * * 5#2#3",
               "0 0 * * mon-", "0 0 * MAR- *", "0 0 * * -MON", "0 0 * * MON/2", "0 0 * * MONDAY", "0 0 * * 5-3L",
               "0 0 * 1-13 *", "0 0 * * 0-7", "0 0 32-3 * *", "0 24-2 * * *", "60-2 0 * * *"]
        for e in bad:
            with self.assertRaises(ValueError, msg=repr(e)):
                next_fire(e, D(2024, 1, 1))
        for e in ["0 0 L * *", "0 0 L,15 * *", "0 0 * * 0#5", "0 0 * * SUNL", "0 0 * * 6L,1#1",
                  "0 0 * * Mon-Fri/2", "0 0 1 dec-jan *", "59-0 23-0 31-1 12-1 6-0", "0 0 * * 06#2"]:
            next_fire(e, D(2024, 1, 1))


class TimeZoneTest(unittest.TestCase):
    EST = -300

    def test_spring_forward_gap_is_skipped(self):
        self.assertEqual(next_fire("30 2 * * *", D(2024, 3, 10), self.EST, True), D(2024, 3, 11, 6, 30))
        self.assertEqual(next_fire("0 3 10 3 *", D(2024, 3, 10), self.EST, True), D(2024, 3, 10, 7, 0))
        self.assertEqual(next_fire("59 1 10 3 *", D(2024, 3, 10), self.EST, True), D(2024, 3, 10, 6, 59))
        self.assertEqual(next_fire("0 2 10 3 *", D(2024, 3, 10), self.EST, True), D(2025, 3, 10, 6, 0))
        # without DST the same local time exists
        self.assertEqual(next_fire("30 2 * * *", D(2024, 3, 10), self.EST, False), D(2024, 3, 10, 7, 30))

    def test_fall_back_hour_runs_twice(self):
        self.assertEqual(next_fire("30 1 * * *", D(2024, 11, 3, 0, 0), self.EST, True), D(2024, 11, 3, 5, 30))
        self.assertEqual(next_fire("30 1 * * *", D(2024, 11, 3, 5, 30), self.EST, True), D(2024, 11, 3, 6, 30))
        self.assertEqual(next_fire("30 1 * * *", D(2024, 11, 3, 6, 30), self.EST, True), D(2024, 11, 4, 6, 30))
        got = []
        cur = D(2024, 11, 3, 4, 59)
        for _ in range(6):
            cur = next_fire("*/30 1 3 11 *", cur, self.EST, True)
            got.append(cur)
        self.assertEqual(got[:4], [D(2024, 11, 3, 5, 0), D(2024, 11, 3, 5, 30), D(2024, 11, 3, 6, 0), D(2024, 11, 3, 6, 30)])
        self.assertEqual(got[4], D(2025, 11, 3, 6, 0))
        self.assertEqual(next_fire("0 2 * * *", D(2024, 11, 2, 12), self.EST, True), D(2024, 11, 3, 7, 0))
        self.assertEqual(next_fire("0 2 * * *", D(2024, 11, 3, 7, 0), self.EST, True), D(2024, 11, 4, 7, 0))

    def test_offsets_without_dst(self):
        self.assertEqual(next_fire("0 0 * * *", D(2024, 3, 10, 4, 59), self.EST, True), D(2024, 3, 10, 5, 0))
        self.assertEqual(next_fire("0 0 * * *", D(2024, 3, 10, 5, 0), self.EST, True), D(2024, 3, 11, 4, 0))
        self.assertEqual(next_fire("0 0 * * 1", D(2024, 3, 10, 0, 0), self.EST, False), D(2024, 3, 11, 5, 0))
        self.assertEqual(next_fire("30 5 * * *", D(2024, 1, 1, 0, 0), 330), D(2024, 1, 2, 0, 0))
        self.assertEqual(next_fire("30 5 * * *", D(2023, 12, 31, 23, 59), 330), D(2024, 1, 1, 0, 0))
        self.assertEqual(next_fire("0 0 1 1 *", D(2023, 12, 31, 9, 59), 840), D(2023, 12, 31, 10, 0))
        self.assertEqual(next_fire("0 0 1 1 *", D(2024, 1, 1, 2, 0), self.EST), D(2024, 1, 1, 5, 0))
        self.assertEqual(next_fire("0 0 1 1 *", D(2024, 1, 1, 5, 0), self.EST), D(2025, 1, 1, 5, 0))
        self.assertEqual(next_fire("15 10 * * *", D(2024, 6, 1, 0, 0), -90), D(2024, 6, 1, 11, 45))

    def test_weekday_and_month_use_local_calendar(self):
        # Sunday 2024-03-10 03:00 UTC is still Saturday 22:00 in New York (no DST change yet at that instant)
        self.assertEqual(next_fire("0 22 * * 6", D(2024, 3, 10, 2, 59), self.EST, False), D(2024, 3, 10, 3, 0))
        self.assertEqual(next_fire("0 22 * * 6", D(2024, 3, 10, 3, 0), self.EST, False), D(2024, 3, 17, 3, 0))
        self.assertEqual(next_fire("0 0 1 3 *", D(2024, 2, 20), self.EST, False), D(2024, 3, 1, 5, 0))
        self.assertEqual(next_fire("0 0 1 3 *", D(2024, 2, 20), -540, False), D(2024, 3, 1, 9, 0))
        self.assertEqual(next_fire("0 0 L 2 *", D(2024, 2, 20), self.EST, False), D(2024, 2, 29, 5, 0))
        self.assertEqual(next_fire("0 12 * * SUN#2", D(2024, 3, 1), self.EST, True), D(2024, 3, 10, 16, 0))
        self.assertEqual(next_fire("0 12 * * SUN#1", D(2024, 10, 7), self.EST, True), D(2024, 11, 3, 17, 0))

    def test_horizon_uses_local_year(self):
        self.assertEqual(next_fire("0 0 29 2 *", D(2096, 3, 1, 12), self.EST, False), D(2104, 2, 29, 5, 0))
        self.assertIsNone(next_fire("0 0 30 2 *", D(2024, 1, 1), self.EST, True))
        self.assertIsNone(next_fire("0 0 29 2 */6", D(2020, 3, 1), self.EST, True))

    def test_utc_range_limits(self):
        self.assertIsNone(next_fire("0 12 31 12 *", D(9999, 12, 31, 12, 0), 0))
        self.assertEqual(next_fire("0 12 31 12 *", D(9999, 12, 31, 11, 59), 0), D(9999, 12, 31, 12, 0))
        # local 2000-01-01 00:00 at UTC+14 is 1999-12-31 10:00 UTC
        self.assertEqual(next_fire("0 0 1 1 *", D(1999, 12, 30), 840), D(1999, 12, 31, 10, 0))
        # the next local midnight would be after 9999-12-31 23:59 UTC
        self.assertIsNone(next_fire("0 0 1 1 *", D(9999, 1, 1, 6, 0), -300))
        self.assertEqual(next_fire("0 0 * * *", D(9999, 12, 31, 3, 0), -300), D(9999, 12, 31, 5, 0))
        self.assertIsNone(next_fire("0 0 * * *", D(9999, 12, 31, 5, 0), -300))

    def test_against_bruteforce_in_zone(self):
        from datetime import timedelta
        rnd = random.Random(1234)

        def offset_at(u, std):
            y = (u + timedelta(minutes=std)).year
            d = datetime(y, 3, 1)
            sun = d + timedelta(days=(6 - d.weekday()) % 7 + 7)
            e = datetime(y, 11, 1)
            esun = e + timedelta(days=(6 - e.weekday()) % 7)
            start = sun.replace(hour=2) - timedelta(minutes=std)
            end = esun.replace(hour=2) - timedelta(minutes=std + 60)
            return std + 60 if start <= u < end else std

        mar, nov = [D(2024, 3, 9, 3), D(2025, 3, 8, 3)], [D(2024, 11, 2, 3), D(2025, 11, 1, 3)]
        cases = [("*/20 1-3 * * *", mar + nov), ("30 0-4 8-14 3,11 *", mar + nov), ("0,30 1,2 * * 0", mar + nov),
                 ("45 1 */2 11 *", nov), ("15 2 9-11 3 *", mar), ("*/45 1-2 3-9 11 *", nov)]
        for std in (-300, 60, -480):
            for e, anchors in cases:
                for anchor in anchors:
                    a = anchor + timedelta(minutes=rnd.randrange(0, 60 * 24))
                    got = next_fire(e, a, std, True)
                    cur = a.replace(second=0, microsecond=0) + timedelta(minutes=1)
                    parts = e.split()
                    for _ in range(60 * 24 * 40):
                        local = cur + timedelta(minutes=offset_at(cur, std))
                        # reuse the plain matcher on the local time
                        if PropertyAndPerfTest._match(parts, local):
                            break
                        cur += timedelta(minutes=1)
                    self.assertEqual(got, cur, (e, std, a))

    def test_many_rare_queries_in_zone(self):
        from datetime import timedelta
        rnd = random.Random(1234)
        exprs = ["0 2 29 2 *", "30 2 8-14 3 SUN", "30 1 1-7 11 SUN", "59 23 29 2 */3", "0 0 31 */2 *"]
        for i in range(400):
            e = exprs[i % len(exprs)]
            a = D(2000, 1, 1) + timedelta(days=rnd.randrange(0, 365 * 40), minutes=rnd.randrange(1440))
            r = next_fire(e, a, rnd.choice([-300, -480, 60, 330]), True)
            if r is not None:
                self.assertGreater(r, a)


class PropertyAndPerfTest(unittest.TestCase):
    def test_against_bruteforce_minutes(self):
        from datetime import timedelta
        rnd = random.Random(1234)
        exprs = ["*/7 */5 * * *", "0 0 * * 1", "30 6 13 * 5", "0-10/3 22,23 1-5 2,3 *", "59 23 28-31 * *",
                 "0 12 * * 6,0", "15 */6 */3 */4 2", "5 4 1,15 * 3"]
        for e in exprs:
            for _ in range(3):
                a = D(2023, 1, 1) + timedelta(minutes=rnd.randrange(0, 60 * 24 * 400), seconds=rnd.randrange(60))
                got = next_fire(e, a)
                m = [x for x in e.split()]
                cur = a.replace(second=0, microsecond=0) + timedelta(minutes=1)
                while True:
                    if self._match(m, cur):
                        break
                    cur += timedelta(minutes=1)
                self.assertEqual(got, cur, (e, a))

    @staticmethod
    def _match(parts, t):
        def field(txt, v, lo, hi):
            for item in txt.split(","):
                step = 1
                if "/" in item:
                    item, s = item.split("/")
                    step = int(s)
                if item == "*":
                    a, b = lo, hi
                elif "-" in item:
                    a, b = map(int, item.split("-"))
                else:
                    a = b = int(item)
                if a <= v <= b and (v - a) % step == 0:
                    return True
            return False
        mi = field(parts[0], t.minute, 0, 59)
        ho = field(parts[1], t.hour, 0, 23)
        mo = field(parts[3], t.month, 1, 12)
        dm = field(parts[2], t.day, 1, 31)
        dw = field(parts[4], (t.weekday() + 1) % 7, 0, 6)
        if parts[2].startswith("*") or parts[4].startswith("*"):
            day = dm and dw
        else:
            day = dm or dw
        return mi and ho and mo and day

    def test_many_rare_queries_fast(self):
        from datetime import timedelta
        rnd = random.Random(1234)
        exprs = ["0 0 29 2 *", "59 23 29 2 */3", "30 4 29 2 1", "0 0 31 */2 *", "0 0 29 2 */6", "15 8 13 * 5",
                 "0 0 31 2,4,6,9,11 *", "5 5 31 12 */1", "0 0 30-31 2 *"]
        base = D(1999, 1, 1)
        count = 0
        for i in range(600):
            e = exprs[i % len(exprs)]
            a = base + timedelta(days=rnd.randrange(0, 365 * 120), minutes=rnd.randrange(1440))
            r = next_fire(e, a)
            count += 1
            if r is not None:
                self.assertGreater(r, a)
                self.assertLessEqual(r.year, a.year + 8)
                self.assertEqual((r.second, r.microsecond), (0, 0))
            if e in ("0 0 31 2,4,6,9,11 *", "0 0 30-31 2 *"):
                self.assertIsNone(r)
        self.assertEqual(count, 600)

    def test_never_matching_is_fast(self):
        for i in range(300):
            self.assertIsNone(next_fire("0 0 30 2 *", D(2000 + i, 1, 1)))
            self.assertIsNone(next_fire("59 23 31 4,6,9,11 *", D(2000 + i, 6, 1)))
